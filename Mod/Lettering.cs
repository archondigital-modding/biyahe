using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using Colossal.Core;
using Game;
using Game.SceneFlow;
using UnityEngine;
using Purpose = Colossal.Serialization.Entities.Purpose;

namespace Biyahe
{
    /// <summary>
    /// Write Everywhere keeps fonts per city and only lists the ones a mod brings: the player would have to add them by hand, and until then
    /// the routes show in its own wide font. So the two sign fonts are added to each city as it opens, unless it already has them.
    /// It also calls them "Biyahe:RouteLetters" in the layouts, and each city keeps a table of what that stands for. That table is filled in
    /// here too, once the layouts are read (a few seconds after the city opens). A font the player chose there is left alone.
    /// </summary>
    internal static class Lettering
    {
        /// <summary>Set once Write Everywhere is found.</summary>
        public static string Folder;
        private static readonly string[] Fonts = { "RouteLetters", "BoardLetters" };
        private static int round;

        /// <summary>
        /// Write Everywhere can turn up before the city opens or minutes after it, and the city can be reopened. So this is started both when a city
        /// has loaded and when Write Everywhere is found, and then waits until both are there.
        /// </summary>
        public static void Start()
        {
            if (Folder == null) return;
            float until = Time.realtimeSinceStartup + 300; int mine = ++round; bool added = false;
            MainThreadDispatcher.RegisterUpdater(() =>
            {
                if (mine != round) return true;                                          // a newer start has taken over
                var game = GameManager.instance; bool last = Time.realtimeSinceStartup > until;
                if (game == null || !game.gameMode.IsGameOrEditor()) return true;        // in the menu: the next city starts it again
                if (game.isGameLoading) return last;
                if (!added && !(added = Add(last))) return last;
                return Match(last);
            });
        }

        public static void Load(Purpose purpose, GameMode mode) => Start();

        private static Type Find(string name) => AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "BelzontWE")?.GetType(name);

        /// <summary>Puts our two fonts into the open city. False while Write Everywhere is still starting.</summary>
        private static bool Add(bool last)
        {
            try
            {
                var type = Find("BelzontWE.FontServer");
                var server = type?.GetProperty("Instance")?.GetValue(null);
                var add = type?.GetMethod("RegisterFont", new[] { typeof(string), typeof(byte[]) });
                var names = type?.GetMethod("GetLoadedFontsNames", Type.EmptyTypes);
                if (server == null && !last) return false;
                if (server == null || add == null || names == null) { Mod.Log.Warn("This version of Write Everywhere does not take fonts this way: add RouteLetters and BoardLetters in its City Fonts tab."); return true; }
                var there = ((IEnumerable)names.Invoke(server, null)).Cast<string>().ToList();
                foreach (var file in Directory.GetFiles(Folder, "*.ttf"))
                {
                    var name = Path.GetFileNameWithoutExtension(file);
                    if (there.Contains(name)) { Mod.Log.Info($"{name} is already in this city."); continue; }
                    Mod.Log.Info($"{name} added to this city: {add.Invoke(server, new object[] { name, File.ReadAllBytes(file) })}");
                }
            }
            catch (Exception e) { Mod.Log.Warn(e, "Could not add the sign lettering: routes show in Write Everywhere's own font."); }
            return true;
        }

        /// <summary>True when there is nothing left to try.</summary>
        private static bool Match(bool last)
        {
            try
            {
                const BindingFlags any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                var type = Find("BelzontWE.WETemplateManager");
                var manager = type?.GetProperty("Instance")?.GetValue(null);
                var set = type?.GetMethod("SetModFontReplacement", any, null, new[] { typeof(string), typeof(string), typeof(string) }, null);
                var table = type?.GetField("m_fontsReplacements", any)?.GetValue(manager) as IDictionary;
                if (manager == null && !last) return false;
                if (manager == null || set == null || table == null) { Mod.Log.Warn("This version of Write Everywhere has no font table this mod knows: pick RouteLetters and BoardLetters for Biyahe in its settings."); return true; }
                var id = typeof(Mod).Assembly.GetName().Name; bool all = true;
                foreach (var font in Fonts)
                {
                    if (table.Contains(id) && ((IDictionary)table[id]).Contains(font)) continue;
                    if (set.Invoke(manager, new object[] { id, font, font }) == null) all = false; else Mod.Log.Info($"Signs now use {font}.");
                }
                if (!all && last) Mod.Log.Warn("Write Everywhere did not read the sign layouts in time: routes show in its own font.");
                return all || last;
            }
            catch (Exception e) { Mod.Log.Warn(e, "Could not match the sign lettering."); return true; }
        }
    }
}
