using System;
using System.Collections.Generic;
using Unity.Mathematics;

namespace Biyahe
{
    /// <summary>Where people sit, in the vehicle's own axes (x towards the kerb, y up, z forwards), and how they face.</summary>
    public struct Seat { public float3 At; public float Turn; }

    public static class Seats
    {
        // Can be changed while the game runs, for fitting.
        public static byte RiderPose = 4, DriverPose = 27;                                // the game's BenchSitting and JoyRideSitting, both counted from the feet
        public static float BenchX = .70f, BenchY = .60f, FrontY = .63f, DriverX = -.46f, DriverY = .63f, DriverZ = .84f;
        public static float SidecarY = .04f, PillionY = .39f, RiderY = .37f, RiderZ = -.12f;

        /// <summary>Jeepney: two long benches along the sides, people face each other with their backs to the windows, and two sit beside the driver.</summary>
        public static List<Seat> Passengers(bool tricycle)
        {
            var s = new List<Seat>();
            if (tricycle)
            {
                s.Add(new Seat { At = new float3(.43f, SidecarY, -.52f) }); s.Add(new Seat { At = new float3(.07f, SidecarY, -.52f) }); s.Add(new Seat { At = new float3(-.47f, PillionY, -.50f) });
                return s;
            }
            for (int i = 0; i < 8; i++)
                foreach (float side in new[] { 1f, -1f }) s.Add(new Seat { At = new float3(side * BenchX, BenchY, .22f - i * .42f), Turn = -side * math.PI / 2 });
            s.Add(new Seat { At = new float3(.62f, FrontY, .84f) }); s.Add(new Seat { At = new float3(.24f, FrontY, .84f) });
            return s;
        }
        public static Seat Driver(bool tricycle) => new Seat { At = tricycle ? new float3(-.47f, RiderY, RiderZ) : new float3(DriverX, DriverY, DriverZ) };
    }
}
