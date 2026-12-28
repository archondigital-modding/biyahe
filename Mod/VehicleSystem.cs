using System;
using System.Collections.Generic;
using System.Linq;
using Colossal.Localization;
using Colossal.Serialization.Entities;
using Game;
using Game.Prefabs;
using Game.SceneFlow;
using Unity.Collections;
using Unity.Entities;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.Scripting;

namespace Biyahe
{
    /// <summary>
    /// Turns the imported models into vehicles: jeepneys from the game's own bus, tricycles from its own taxi. The depots pick from every
    /// vehicle of their kind, so nothing else is needed for them to go out. Saves refer to them by name, so a name never changes.
    /// </summary>
    public sealed partial class VehicleSystem : GameSystemBase
    {
        private PrefabSystem prefabs;
        private EntityQuery all;
        private int tick, seen = -1;
        private bool described;
        private readonly HashSet<string> ready = new HashSet<string>(StringComparer.Ordinal), failed = new HashSet<string>(StringComparer.Ordinal);

        [Preserve]
        protected override void OnCreate()
        {
            base.OnCreate();
            prefabs = World.GetOrCreateSystemManaged<PrefabSystem>();
            all = GetEntityQuery(ComponentType.ReadOnly<PrefabData>());
        }

        /// <summary>Before a city loads: its save may hold our vehicles.</summary>
        protected override void OnGamePreload(Colossal.Serialization.Entities.Purpose purpose, GameMode mode) { base.OnGamePreload(purpose, mode); Scan(); }

        [Preserve]
        protected override void OnUpdate() { if (tick++ % 120 == 0) Scan(); }

        private void Scan()
        {
            if (ready.Count + failed.Count == Fleet.All.Length && plated.Count == Fleet.JeepneyPlates + Fleet.TricyclePlates) return;
            int count = all.CalculateEntityCount(); if (count == seen) return; seen = count;
            CarPrefab bus = null, taxi = null; var men = new List<HumanPrefab>(); var meshes = new Dictionary<string, RenderPrefab>(StringComparer.Ordinal);
            using (var entities = all.ToEntityArray(Allocator.Temp))
                foreach (var e in entities)
                {
                    if (!prefabs.TryGetPrefab<PrefabBase>(e, out var p) || p == null || string.IsNullOrEmpty(p.name)) continue;
                    if (p is HumanPrefab h) { if (h.isBuiltin && h.m_Meshes != null && h.m_Meshes.Length > 0 && h.TryGet<Game.Prefabs.Resident>(out var who) && who.m_Age == Game.Prefabs.AgeMask.Adult) men.Add(h); }
                    else if (p is RenderPrefab r) { if (r.name.StartsWith(Fleet.Prefix, StringComparison.Ordinal) && !r.name.Contains("_LOD")) meshes[r.name.Split(' ')[0]] = r; }
                    else if (p is CarPrefab c && c.isBuiltin && c.m_Meshes != null && c.m_Meshes.Length > 0 && !c.Has<ContentPrerequisite>() && !c.Has<CarTractor>())
                    {
                        if (c.TryGet<PublicTransport>(out var pt) && pt.m_TransportType == TransportType.Bus && (pt.m_Purposes & PublicTransportPurpose.TransportLine) != 0 && Better(c, bus)) bus = c;
                        if (c.Has<Taxi>() && Better(c, taxi)) taxi = c;
                    }
                }
            if (bus == null || taxi == null) return;                                     // the base game's vehicles are not loaded yet
            if (driver == null) driver = Driver(men);
            if (!described) { described = true; Mod.Log.Info($"Made from '{bus.name}' and '{taxi.name}'"); Describe(bus); Describe(taxi); }
            Plates(meshes);
            foreach (var m in Fleet.All)
            {
                if (ready.Contains(m.Name) || failed.Contains(m.Name) || !meshes.TryGetValue(m.Name, out var mesh)) continue;
                try { Make(m, mesh, m.Tricycle ? taxi : bus); ready.Add(m.Name); Mod.Log.Info($"{m.Name} is ready, {(mesh.Has<ProceduralAnimationProperties>() ? "with" : "WITHOUT")} turning wheels, {(mesh.Has<EmissiveProperties>() ? "with" : "WITHOUT")} lamps"); }
                catch (Exception e) { failed.Add(m.Name); Mod.Log.Error(e, m.Name + " could not be made"); }
            }
        }

        /// <summary>Always the same one, whatever order the game loads them in; a fuel one if there is one, as jeepneys burn diesel.</summary>
        private static bool Better(CarPrefab c, CarPrefab than)
        {
            if (than == null) return true;
            bool a = (c.m_EnergyType & Game.Vehicles.EnergyTypes.Fuel) != 0, b = (than.m_EnergyType & Game.Vehicles.EnergyTypes.Fuel) != 0;
            return a != b ? a : string.CompareOrdinal(c.name, than.name) < 0;
        }

        private void Make(Model m, RenderPrefab mesh, CarPrefab from)
        {
            if (prefabs.TryGetPrefab(new PrefabID(nameof(CarPrefab), m.Name), out _)) return;
            var car = (CarPrefab)from.Clone(m.Name);
            car.Remove<ObsoleteIdentifiers>(); car.Remove<ThemeObject>(); car.Remove<Unlockable>(); car.Remove<ObjectSubObjects>(); car.Remove<AssetPackItem>();
            car.m_Meshes = new[] { new ObjectMeshInfo { m_Mesh = mesh, m_Position = default, m_Rotation = quaternion.identity } };
            car.m_MaxSpeed = m.Tricycle ? Fleet.TricycleSpeed : Fleet.JeepneySpeed;
            car.m_Acceleration = math.min(car.m_Acceleration, m.Tricycle ? 3f : 2.5f);
            // A depot that may use electric taxis never sends a fuel one while an electric one exists; tricycles come as both.
            car.m_EnergyType = m.Tricycle ? Game.Vehicles.EnergyTypes.FuelAndElectricity : Game.Vehicles.EnergyTypes.Fuel;
            if (car.TryGet<PublicTransport>(out var line)) line.m_PassengerCapacity = Fleet.JeepneySeats;
            if (car.TryGet<Taxi>(out var hire)) hire.m_PassengerCapacity = Fleet.TricycleSeats;
            var parts = new List<ObjectSubObjectInfo>();
            if (driver != null)
            {
                var at = Seats.Driver(m.Tricycle);
                parts.Add(new ObjectSubObjectInfo { m_Object = driver, m_Position = at.At, m_Rotation = quaternion.RotateY(at.Turn), m_Probability = 100 });
            }
            var plate = plateSet[m.Tricycle ? 1 : 0]; if (plate != null) parts.Add(new ObjectSubObjectInfo { m_Object = plate, m_Position = default, m_Rotation = quaternion.identity, m_Probability = 100 });
            if (parts.Count > 0) car.AddComponent<ObjectSubObjects>().m_SubObjects = parts.ToArray();
            if (car.TryGet<ActivityLocation>(out var doors) && doors.m_Locations != null) Doors(m, doors);
            if (car.TryGet<EffectSource>(out var fx) && fx.m_Effects != null)
                foreach (var e in fx.m_Effects)
                {
                    e.m_Scale = 1; string what = e.m_Effect == null ? "" : e.m_Effect.name;
                    if (!what.Contains("Headlight") && !what.Contains("Highbeam")) continue;        // engine and the like stay in the middle
                    // Both beams leave from our lamps; the motorcycle has only one, on the driver's side.
                    e.m_PositionOffset = m.Tricycle ? new float3(-.47f, .88f, .85f) : new float3(math.sign(e.m_PositionOffset.x) * .44f, 1.05f, 3.12f);
                }
            if (!prefabs.AddPrefab(car)) throw new InvalidOperationException("the game refused the prefab");
            Name(m);
        }

        private readonly StaticObjectPrefab[] plateSet = new StaticObjectPrefab[2];
        private readonly HashSet<string> plated = new HashSet<string>(StringComparer.Ordinal);
        /// <summary>
        /// Number plates. The vehicle carries an empty stand-in; the game puts one of the plates made for it there, picked by the vehicle's own
        /// random number, so it stays the same after saving. One part holds both plates of a jeepney, so front and back match.
        /// </summary>
        private void Plates(Dictionary<string, RenderPrefab> meshes)
        {
            int before = plated.Count;
            for (int k = 0; k < 2; k++)
                if (plateSet[k] == null)
                {
                    var any = PrefabBase.Create<StaticObjectPrefab>(Fleet.Prefix + (k == 1 ? "PlatesTricycle" : "PlatesJeepney")); any.m_Meshes = new ObjectMeshInfo[0]; any.AddComponent<PlaceholderObject>();
                    if (prefabs.AddPrefab(any)) plateSet[k] = any; else throw new InvalidOperationException("the game refused the set of plates");
                }
            for (int k = 0; k < 2; k++)
                foreach (var name in Fleet.Plates(k == 1))
                {
                    if (plated.Contains(name) || !meshes.TryGetValue(name, out var mesh)) continue;
                    plated.Add(name);
                    try
                    {
                        var one = PrefabBase.Create<StaticObjectPrefab>(name + "Part"); one.m_Meshes = new[] { new ObjectMeshInfo { m_Mesh = mesh, m_Position = default, m_Rotation = quaternion.identity } };
                        var pick = one.AddComponent<SpawnableObject>(); pick.m_Placeholders = new ObjectPrefab[] { plateSet[k] }; pick.m_Probability = 100;
                        if (!prefabs.AddPrefab(one)) throw new InvalidOperationException("the game refused the plate");
                        if (plated.Count == before + 1) Mod.Log.Info($"{name}: {mesh.bounds.min} to {mesh.bounds.max}");
                    }
                    catch (Exception e) { Mod.Log.Error(e, name + " could not be made"); }
                }
            if (plated.Count > before) Mod.Log.Info($"{plated.Count} number plates are ready");
        }

        public static readonly HashSet<Entity> Drivers = new HashSet<Entity>();
        private StaticObjectPrefab driver;
        /// <summary>
        /// A man from the game's own population as a fixed part of the vehicle: he has no home, job or path, so nothing can call him away,
        /// and he comes and goes with the vehicle.
        /// </summary>
        private StaticObjectPrefab Driver(List<HumanPrefab> people)
        {
            people.Sort((a, b) => string.CompareOrdinal(a.name, b.name)); Mod.Log.Info("Adults in the game: " + string.Join(", ", people.Select(h => $"{h.name} ({h.m_Gender})")));
            var man = people.FirstOrDefault(h => h.m_Gender == GenderMask.Male) ?? people.FirstOrDefault(); if (man == null) return null;
            var d = PrefabBase.Create<StaticObjectPrefab>(Fleet.Prefix + "Driver01"); d.m_Meshes = man.m_Meshes.Select(x => new ObjectMeshInfo { m_Mesh = x.m_Mesh, m_Position = x.m_Position, m_Rotation = x.m_Rotation, m_RequireState = x.m_RequireState }).ToArray();
            d.AddComponent<AtTheWheel>();
            if (!prefabs.AddPrefab(d)) throw new InvalidOperationException("the game refused the driver");
            Drivers.Add(prefabs.GetEntity(d)); return d;
        }

        /// <summary>Jeepney passengers use the step at the back; tricycle passengers the sidecar, and one sits behind the driver.</summary>
        private static void Doors(Model m, ActivityLocation doors)
        {
            int i = 0;
            foreach (var l in doors.m_Locations)
            {
                bool off = l.m_Activity != null && l.m_Activity.name.StartsWith("Disembarking", StringComparison.Ordinal);
                if (m.Tricycle) l.m_Position = i % 2 == 0 ? new float3(1f, .3f, i == 0 ? .05f : -.25f) : new float3(-.8f, .3f, -.35f);
                else { l.m_Position = new float3(off ? (i % 2 == 0 ? -.25f : .25f) : 0f, .45f, -3.65f); l.m_Rotation = quaternion.RotateY(off ? math.PI : 0f); }
                i++;
            }
        }

        private static readonly List<KeyValuePair<string, MemorySource>> texts = new List<KeyValuePair<string, MemorySource>>();
        private static void Name(Model m)
        {
            var manager = GameManager.instance?.localizationManager; if (manager == null) return;
            foreach (var locale in manager.GetSupportedLocales())
            {
                var source = new MemorySource(new Dictionary<string, string> { [$"Assets.NAME[{m.Name}]"] = m.Title, [$"Assets.DESCRIPTION[{m.Name}]"] = m.About });
                manager.AddSource(locale, source); texts.Add(new KeyValuePair<string, MemorySource>(locale, source));
            }
        }
        public static void Forget() { var manager = GameManager.instance?.localizationManager; if (manager != null) foreach (var t in texts) manager.RemoveSource(t.Key, t.Value); texts.Clear(); }

        /// <summary>Writes down how the stock vehicle is put together, for tuning ours.</summary>
        private static void Describe(CarPrefab c)
        {
            Mod.Log.Info($"{c.name}: {JsonUtility.ToJson(c)}");
            foreach (var x in c.components)
            {
                var text = $"  {x.GetType().Name}: {JsonUtility.ToJson(x)}";
                if (x is ActivityLocation a && a.m_Locations != null) text = "  ActivityLocation: " + string.Join("; ", a.m_Locations.Select(l => $"{l.m_Activity?.name} at {l.m_Position} turned {((Quaternion)l.m_Rotation).eulerAngles}"));
                if (x is EffectSource f && f.m_Effects != null) text = "  EffectSource: " + string.Join("; ", f.m_Effects.Select(e => $"{e.m_Effect?.name} at {e.m_PositionOffset} turned {((Quaternion)e.m_Rotation).eulerAngles} scale {e.m_Scale} strength {e.m_Intensity} mesh {e.m_ParentMesh}"));
                Mod.Log.Info(text);
            }
            foreach (var m in c.m_Meshes)
                if (m.m_Mesh is RenderPrefab r)
                {
                    Mod.Log.Info($"  mesh {r.name} at {m.m_Position}, {r.bounds.min} to {r.bounds.max}, parts: {string.Join(", ", r.components.Select(x => x.GetType().Name))}");
                    if (r.TryGet<ProceduralAnimationProperties>(out var p) && p.m_Bones != null) Mod.Log.Info("    bones: " + string.Join("; ", p.m_Bones.Select(b => $"{b.name} {b.m_Type} in {b.parentId} at {b.position} turned {b.rotation.eulerAngles}")));
                    if (r.TryGet<EmissiveProperties>(out var e) && e.hasMultiLights) Mod.Log.Info("    lamps: " + string.Join("; ", e.m_MultiLights.Select(l => $"{l.purpose} {l.intensity}/{l.luminance} {l.color}")));
                }
        }
    }

    /// <summary>What a figure needs to be drawn as a dressed, seated person.</summary>
    public sealed class AtTheWheel : ComponentBase
    {
        public override void GetPrefabComponents(HashSet<ComponentType> components) { }
        public override void GetArchetypeComponents(HashSet<ComponentType> components)
        {
            components.Add(ComponentType.ReadWrite<Game.Creatures.Human>()); components.Add(ComponentType.ReadWrite<Game.Creatures.RidePassengerAnimation>()); components.Add(ComponentType.ReadWrite<Game.Objects.Color>()); components.Add(ComponentType.ReadWrite<Game.Objects.Surface>());
        }
    }
}
