using System;
using System.Collections.Generic;
using Colossal.Mathematics;
using Game;
using Game.Common;
using Game.Creatures;
using Game.Objects;
using Game.Prefabs;
using Game.Rendering;
using Game.Tools;
using Game.Vehicles;
using Unity.Collections;
using Unity.Entities;
using Unity.Mathematics;
using UnityEngine.Scripting;

namespace Biyahe
{
    /// <summary>
    /// Shows the people inside. The game hides everyone who boards a bus or taxi; here they are put on a seat instead, the way the game
    /// itself seats visitors on park rides. Getting on and off stays entirely the game's business.
    /// </summary>
    public sealed partial class SeatSystem : GameSystemBase
    {
        private EntityQuery buses, taxis, walking, drivers;
        private EndFrameBarrier barrier;
        private readonly Dictionary<Entity, bool> ours = new Dictionary<Entity, bool>();     // vehicle prefab -> is a tricycle
        public static int Seated, Version;                                                   // raise Version to seat everyone again
        private int version;

        public override int GetUpdateInterval(SystemUpdatePhase phase) => 8;

        [Preserve]
        protected override void OnCreate()
        {
            base.OnCreate();
            barrier = World.GetOrCreateSystemManaged<EndFrameBarrier>();
            ComponentType none = ComponentType.Exclude<Deleted>(), temp = ComponentType.Exclude<Temp>();
            buses = GetEntityQuery(ComponentType.ReadOnly<Game.Vehicles.PublicTransport>(), ComponentType.ReadOnly<Car>(), ComponentType.ReadOnly<Passenger>(), ComponentType.ReadOnly<PrefabRef>(), none, temp);
            taxis = GetEntityQuery(ComponentType.ReadOnly<Game.Vehicles.Taxi>(), ComponentType.ReadOnly<Passenger>(), ComponentType.ReadOnly<PrefabRef>(), none, temp);
            walking = GetEntityQuery(ComponentType.ReadOnly<RidePassengerAnimation>(), ComponentType.ReadOnly<HumanCurrentLane>(), none);
            drivers = GetEntityQuery(ComponentType.ReadOnly<RidePassengerAnimation>(), ComponentType.ReadOnly<Owner>(), ComponentType.ReadOnly<Relative>(), ComponentType.ReadOnly<PrefabRef>(), ComponentType.Exclude<CurrentVehicle>(), none, temp);
        }

        [Preserve]
        protected override void OnUpdate()
        {
            if (ours.Count < Fleet.All.Length && !Learn()) return;
            var todo = barrier.CreateCommandBuffer(); bool again = version != Version; version = Version;
            // Someone who has got off and walks again is no longer on a seat.
            if (!walking.IsEmptyIgnoreFilter)
                using (var a = walking.ToEntityArray(Allocator.Temp)) foreach (var e in a) { todo.RemoveComponent<RidePassengerAnimation>(e); todo.RemoveComponent<Relative>(e); }
            int seated = 0;
            using (var a = buses.ToEntityArray(Allocator.Temp)) foreach (var v in a) seated += Fill(v, todo, again);
            using (var a = taxis.ToEntityArray(Allocator.Temp)) foreach (var v in a) seated += Fill(v, todo, again);
            Seated = seated;
            using (var a = drivers.ToEntityArray(Allocator.Temp))
                foreach (var d in a)
                {
                    if (!VehicleSystem.Drivers.Contains(EntityManager.GetComponentData<PrefabRef>(d).m_Prefab)) continue;
                    if (EntityManager.GetComponentData<RidePassengerAnimation>(d).m_Activity != Seats.DriverPose) todo.SetComponent(d, new RidePassengerAnimation { m_Activity = Seats.DriverPose });
                    if (again && ours.TryGetValue(EntityManager.GetComponentData<PrefabRef>(EntityManager.GetComponentData<Owner>(d).m_Owner).m_Prefab, out bool tri)) { var s = Seats.Driver(tri); todo.SetComponent(d, new Relative { m_Position = s.At, m_Rotation = quaternion.RotateY(s.Turn), m_BoneIndex = new int3(0, -1, -1) }); }
                }
        }

        private bool Learn()
        {
            var prefabs = World.GetExistingSystemManaged<PrefabSystem>();
            // Vehicles can turn up one by one while the game is still loading models.
            foreach (var m in Fleet.All) if (prefabs.TryGetPrefab(new PrefabID(nameof(CarPrefab), m.Name), out var p)) ours[prefabs.GetEntity(p)] = m.Tricycle;
            return ours.Count > 0;
        }

        private int Fill(Entity vehicle, EntityCommandBuffer todo, bool again)
        {
            if (!ours.TryGetValue(EntityManager.GetComponentData<PrefabRef>(vehicle).m_Prefab, out bool tricycle)) return 0;
            var people = EntityManager.GetBuffer<Passenger>(vehicle, true); if (people.Length == 0) return 0;
            var seats = Seats.Passengers(tricycle); var taken = new bool[seats.Count]; var waiting = new List<Entity>(); int seated = 0;
            for (int i = 0; i < people.Length; i++)
            {
                var p = people[i].m_Passenger;
                if (!EntityManager.Exists(p) || !EntityManager.HasComponent<Human>(p) || EntityManager.HasComponent<HumanCurrentLane>(p) || !EntityManager.HasComponent<CurrentVehicle>(p)) continue;     // pets stay on a lap, out of sight
                var state = EntityManager.GetComponentData<CurrentVehicle>(p); if (state.m_Vehicle != vehicle || (state.m_Flags & CreatureVehicleFlags.Ready) == 0 || (state.m_Flags & (CreatureVehicleFlags.Entering | CreatureVehicleFlags.Exiting)) != 0) continue;
                if (!EntityManager.HasComponent<Relative>(p) || again) { waiting.Add(p); continue; }
                // One person to a seat. Whoever sits on a taken one, or where there is no seat (it moved in a later version), is placed afresh.
                var at = EntityManager.GetComponentData<Relative>(p).m_Position; int s = seats.FindIndex(x => math.distancesq(x.At, at) < .001f);
                if (s < 0 || taken[s]) { waiting.Add(p); continue; }
                taken[s] = true; seated++;
            }
            if (waiting.Count == 0) return seated;
            var dice = Unity.Mathematics.Random.CreateFromIndex((uint)(vehicle.Index * 31 + people.Length)); bool hidden = EntityManager.HasComponent<Unspawned>(vehicle);
            foreach (var p in waiting)
            {
                int s = Free(taken, ref dice);
                if (s < 0)                                                                    // no seat left, as with a family of four in a tricycle: rides along unseen
                {
                    if (!EntityManager.HasComponent<Relative>(p)) continue;
                    todo.RemoveComponent<Relative>(p); todo.RemoveComponent<RidePassengerAnimation>(p); todo.RemoveComponent<InterpolatedTransform>(p);
                    todo.AddComponent(p, default(Unspawned)); todo.AddComponent(p, default(Updated)); todo.AddComponent(p, default(BatchesUpdated)); continue;
                }
                taken[s] = true; seated++; var seat = seats[s];
                todo.AddComponent(p, new Relative { m_Position = seat.At, m_Rotation = quaternion.RotateY(seat.Turn), m_BoneIndex = new int3(0, -1, -1) });
                todo.AddComponent(p, new RidePassengerAnimation { m_Activity = Seats.RiderPose });
                if (!EntityManager.HasComponent<InterpolatedTransform>(p)) todo.AddComponent(p, new InterpolatedTransform(EntityManager.GetComponentData<Transform>(vehicle)));
                if (!hidden) todo.RemoveComponent<Unspawned>(p);
                todo.AddComponent(p, default(Updated)); todo.AddComponent(p, default(BatchesUpdated));
            }
            return seated;
        }

        private static int Free(bool[] taken, ref Unity.Mathematics.Random dice)
        {
            int n = 0; foreach (bool t in taken) if (!t) n++; if (n == 0) return -1;
            n = dice.NextInt(n); for (int i = 0; i < taken.Length; i++) if (!taken[i] && n-- == 0) return i; return -1;
        }
    }
}
