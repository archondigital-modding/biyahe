using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Colossal.Core;
using Colossal.IO.AssetDatabase;
using Colossal.Logging;
using Colossal.UI;
using Game;
using Game.Modding;
using Game.SceneFlow;

namespace Biyahe
{
    /// <summary>
    /// Adds the jeepneys and tricycles (VehicleSystem) and offers the jeepney sign layouts to Write Everywhere, if the player has it.
    /// Without it the painted routes show.
    /// Write Everywhere is found by name at run time, so it is never required.
    /// </summary>
    public class Mod : IMod
    {
        public static readonly ILog Log = LogManager.GetLogger("Biyahe").SetShowsErrorsInUI(false);
        /// <summary>Where the game's menus find our pictures, or null.</summary>
        public static string Icons;
        private bool done;

        public void OnLoad(UpdateSystem updateSystem)
        {
            Log.Info($"Biyahe {typeof(Mod).Assembly.GetName().Version} loading");
            try
            {
                if (GameManager.instance.modManager.TryGetExecutableAsset(this, out var self))
                {
                    var icons = Path.Combine(Path.GetDirectoryName(self.path), "icons");
                    if (Directory.Exists(icons)) { UIManager.defaultUISystem.AddHostLocation("biyahe", icons, false); Icons = "coui://biyahe/"; }
                }
            }
            catch (Exception e) { Log.Warn(e, "No pictures for the vehicle picker"); }
            // New vehicles have to be there before the game sets up new prefabs in the same step.
            updateSystem.UpdateBefore<VehicleSystem, Game.Prefabs.PrefabInitializeSystem>(SystemUpdatePhase.PrefabUpdate);
            updateSystem.UpdateAt<SeatSystem>(SystemUpdatePhase.GameSimulation);
            GameManager.instance.onGameLoadingComplete += Lettering.Load;
            // Mods load in any order: keep looking for a minute, and again if the playset changes.
            float until = UnityEngine.Time.realtimeSinceStartup + 60;
            MainThreadDispatcher.RegisterUpdater(() => { bool late = UnityEngine.Time.realtimeSinceStartup > until; Connect(late); return done || late; });
            if (AssetDatabase<ParadoxMods>.instance.dataSource is ParadoxModsDataSource mods) mods.onAfterActivePlaysetOrModStatusChanged += TryConnect;
        }

        private void TryConnect() => Connect(true);

        private void Connect(bool say)
        {
            if (done) return;
            try
            {
                var we = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "BelzontWE");
                if (we == null) { if (say) Log.Info("Write Everywhere is not active: jeepneys keep their painted routes."); return; }
                if (!GameManager.instance.modManager.TryGetExecutableAsset(this, out var asset)) { Log.Warn("Could not find this mod's own folder."); return; }
                var folder = Path.GetDirectoryName(asset.path);
                var layouts = Call(we, "TemplatesManagementBridge", "RegisterCustomTemplates", Path.Combine(folder, "layouts"));
                var fonts = Call(we, "FontManagementBridge", "RegisterModFonts", Path.Combine(folder, "fonts"));
                done = layouts;
                Lettering.Folder = Path.Combine(folder, "fonts"); Lettering.Start();
                Log.Info($"Write Everywhere found. Sign layouts: {(layouts ? "ready" : "failed")}, lettering: {(fonts ? "ready" : "failed")}. Rename a bus line to change the route on its jeepneys.");
            }
            catch (Exception e) { if (say) Log.Warn(e, "Could not connect to Write Everywhere: jeepneys keep their painted routes."); }
        }

        private static bool Call(Assembly we, string type, string method, string folder)
        {
            var m = we.GetType("BelzontWE.Bridge." + type)?.GetMethod(method, BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(Assembly), typeof(string) }, null);
            if (m == null) { Log.Warn($"This version of Write Everywhere has no {type}.{method}."); return false; }
            return !(m.Invoke(null, new object[] { typeof(Mod).Assembly, folder }) is bool ok) || ok;
        }

        public void OnDispose()
        {
            VehicleSystem.Forget();
            if (Icons != null) { UIManager.defaultUISystem.RemoveHostLocation("biyahe"); Icons = null; }
            GameManager.instance.onGameLoadingComplete -= Lettering.Load;
            if (AssetDatabase<ParadoxMods>.instance.dataSource is ParadoxModsDataSource mods) mods.onAfterActivePlaysetOrModStatusChanged -= TryConnect;
        }
    }
}
