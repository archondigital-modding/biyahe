// One-off helper, never published: opens the editor, imports the kit with the game's own importer, puts wheels, lamps and
// colours on the models and closes the game. Remove or rename the DLL afterwards.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Colossal.IO.AssetDatabase;
using Colossal.Logging;
using Colossal.Serialization.Entities;
using Game;
using Game.Modding;
using Game.Prefabs;
using Game.SceneFlow;
using Game.Settings;
using Game.UI.Editor;
using Unity.Entities;
using Unity.Mathematics;
using UnityEngine;
using Purpose = Game.Prefabs.EmissiveProperties.Purpose;

namespace Biyahe.Import
{
    public class ImportMod : IMod
    {
        private const string Root = @"X:\Documents\Working Files\CS2 Modding\biyahe\Assets";
        private static readonly ILog Log = LogManager.GetLogger("BiyaheImport").SetShowsErrorsInUI(false);
        private static bool started;

        public void OnLoad(UpdateSystem updateSystem) { Log.Info("Import helper loaded"); GameManager.instance.onGameLoadingComplete += Loaded; }
        public void OnDispose() { GameManager.instance.onGameLoadingComplete -= Loaded; }

        private static async void Loaded(Colossal.Serialization.Entities.Purpose purpose, GameMode mode)
        {
            try
            {
                if (mode == GameMode.MainMenu && !started)
                {
                    started = true; await Task.Delay(8000); Log.Info("Opening the editor");
                    await GameManager.instance.Load(GameMode.Editor, Colossal.Serialization.Entities.Purpose.NewMap);
                }
                else if (mode == GameMode.Editor)
                {
                    await Task.Delay(5000);
                    foreach (var m in Fleet.All)
                        try { await Bring(m); } catch (Exception e) { Log.Error(e, m.Name + " failed"); }
                    foreach (var n in Fleet.Plates(false).Concat(Fleet.Plates(true)))
                        try { await Plate(n); } catch (Exception e) { Log.Error(e, n + " failed"); }
                    Log.Info("ALL DONE, closing the game"); await Task.Delay(20000); GameManager.QuitGame();
                }
            }
            catch (Exception e) { Log.Error(e, "Import stopped"); }
        }

        private static async Task Plate(string name)
        {
            var made = await AssetImportPanel.ImportAssets(Root, Path.Combine(Root, name), SharedSettings.instance.editor.importSeed, AssetImportPanel.Preset.None, null, World.DefaultGameObjectInjectionWorld, Log);
            await Task.Delay(250);
            foreach (var (prefab, source) in made.rootPrefabs) if (prefab is RenderPrefab m) Log.Info($"plate '{m.name}' {m.bounds.min} to {m.bounds.max}, {m.indexCount / 3} triangles, {string.Join(", ", m.components.Select(x => x.GetType().Name))}"); else Log.Info($"plate: got {prefab.GetType().Name} '{prefab.name}'");
        }

        private static async Task Bring(Model model)
        {
            var world = World.DefaultGameObjectInjectionWorld;
            Log.Info("Importing " + model.Name);
            var made = await AssetImportPanel.ImportAssets(Root, Path.Combine(Root, model.Name), SharedSettings.instance.editor.importSeed, AssetImportPanel.Preset.None, null, world, Log);
            // The game sets the new prefabs up during the next frames, with the parts they have now. A part added before that is done crashes it.
            await Task.Delay(1500);
            foreach (var (prefab, source) in made.rootPrefabs)
            {
                Log.Info($"  got {prefab.GetType().Name} '{prefab.name}'");
                if (!(prefab is RenderPrefab mesh)) continue;
                var lods = mesh.TryGet<LodProperties>(out var l) && l.m_LodMeshes != null ? l.m_LodMeshes : new RenderPrefab[0];
                Log.Info($"  size {mesh.bounds.min} to {mesh.bounds.max}, {mesh.indexCount / 3} triangles, {lods.Length} simpler versions");
                Rig(mesh, model); Lamps(mesh, model); Paint(mesh, model);
                foreach (var lod in lods) Rig(lod, model);
                foreach (var p in lods.Concat(new[] { mesh })) { p.asset.MarkDirty(); p.asset.Save(force: true); }     // in use from the next start
            }
        }

        /// <summary>Every wheel gets a frame square with the vehicle, whatever the model file says about its bones.</summary>
        private static void Rig(RenderPrefab mesh, Model model)
        {
            if (!mesh.TryGet<ProceduralAnimationProperties>(out var a) || a.m_Bones == null || a.m_Bones.Length == 0) { Log.Error($"  {mesh.name} came in without its wheels' bones"); return; }
            Log.Info($"  {mesh.name} bones: " + string.Join(", ", a.m_Bones.Select(b => $"{b.name}<{b.parentId} {b.position}")));
            int root = Array.FindIndex(a.m_Bones, b => !b.name.StartsWith("Wheel", StringComparison.Ordinal)), found = 0;
            for (int i = 0; i < a.m_Bones.Length; i++)
            {
                var b = a.m_Bones[i]; int w = Array.FindIndex(model.Wheels, x => x.Name == b.name); var at = Vector3.zero;
                b.m_Type = BoneType.None; b.parentId = -1;
                if (w >= 0) { found++; var x = model.Wheels[w]; at = new Vector3(x.X, x.Y, x.Z); b.m_Type = x.Steers ? BoneType.SteeringTire : BoneType.RollingTire; b.parentId = root; }
                b.position = at; b.rotation = Quaternion.identity; b.scale = Vector3.one; b.bindPose = Matrix4x4.Translate(-at);
            }
            if (found != model.Wheels.Length || root < 0) Log.Error($"  {mesh.name}: {found} of {model.Wheels.Length} wheels found, root {root}");
        }

        // The numbers are those in the light texture (build_atlas.py).
        // Strength is relative to what the importer worked out from the texture, which is how the stock bus has it.
        private static readonly Dictionary<int, (Purpose what, float strength)> Lights = new Dictionary<int, (Purpose, float)>
        {
            [1] = (Purpose.Headlight_LowBeam, 1), [2] = (Purpose.RearLight, 1), [3] = (Purpose.TaxiLights, .6f), [4] = (Purpose.TaxiLights, .8f),
            [5] = (Purpose.TaxiLights, .8f), [6] = (Purpose.TaxiLights, .8f), [7] = (Purpose.TaxiLights, .02f), [8] = (Purpose.TaxiLights, .3f)
        };
        private static void Lamps(RenderPrefab mesh, Model model)
        {
            if (!mesh.TryGet<EmissiveProperties>(out var e) || !e.hasMultiLights) { Log.Error($"  {mesh.name} came in without separate lamps"); return; }
            foreach (var l in e.m_MultiLights)
            {
                Log.Info($"  lamp {l.layerId}: colour {l.color}, intensity {l.intensity}, luminance {l.luminance}");
                if (Lights.TryGetValue(l.layerId, out var x)) { l.purpose = x.what; l.intensity = x.strength / Mathf.Max(l.luminance, .01f); l.responseTime = .15f; }
            }
        }

        private static void Paint(RenderPrefab mesh, Model model)
        {
            var c = mesh.AddOrGetComponent<ColorProperties>(); c.m_VariationRanges = new int3(2, 6, 6);
            c.m_ColorVariations = model.Paint.Select(p => new ColorProperties.VariationSet { m_Colors = new[] { new Color(p[0] / 255f, p[1] / 255f, p[2] / 255f), new Color(p[3] / 255f, p[4] / 255f, p[5] / 255f), Color.white } }).ToList();
        }
    }
}
