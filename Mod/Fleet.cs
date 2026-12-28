using System;
using System.Collections.Generic;

namespace Biyahe
{
    /// <summary>One wheel, in the game's axes: x towards the kerb, y up, z forwards. Its height is its radius.</summary>
    public struct Wheel { public string Name; public float X, Y, Z; public bool Steers; }

    /// <summary>What the game needs to know about a model that the model file cannot say. Used by the importer and by the mod.</summary>
    public sealed class Model
    {
        public string Name, Title, About;
        public bool Tricycle;
        public Wheel[] Wheels;
        /// <summary>Body colour and second colour, as red, green, blue: one pair per look.</summary>
        public int[][] Paint;
    }

    public static class Fleet
    {
        public const string Prefix = "BYH";
        public const int JeepneySeats = 18, TricycleSeats = 3;
        /// <summary>How many different number plates there are (AssetKit/build_plates.py).</summary>
        public const int JeepneyPlates = 40, TricyclePlates = 24;
        public static IEnumerable<string> Plates(bool tricycle) { for (int i = 1; i <= (tricycle ? TricyclePlates : JeepneyPlates); i++) yield return $"{Prefix}Plate{(tricycle ? 'T' : 'J')}{i:00}"; }
        public const float JeepneySpeed = 60, TricycleSpeed = 40;

        private static readonly Wheel[] Four =
        {
            new Wheel { Name = "WheelFL", X = -.80f, Y = .39f, Z = 2.42f, Steers = true }, new Wheel { Name = "WheelFR", X = .80f, Y = .39f, Z = 2.42f, Steers = true },
            new Wheel { Name = "WheelBL", X = -.80f, Y = .39f, Z = -1.62f }, new Wheel { Name = "WheelBR", X = .80f, Y = .39f, Z = -1.62f }
        };
        private static readonly Wheel[] Three =
        {
            new Wheel { Name = "WheelF", X = -.47f, Y = .30f, Z = .86f, Steers = true }, new Wheel { Name = "WheelB", X = -.47f, Y = .30f, Z = -.42f }, new Wheel { Name = "WheelS", X = .74f, Y = .30f, Z = -.30f }
        };

        // No yellow bodies: the route sign on the side is yellow and has to stand out.
        public static readonly Model[] All =
        {
            Jeepney(1, "Bacood - Stop & Shop", new[] { 236, 232, 222, 242, 190, 20 }, new[] { 236, 232, 222, 30, 84, 160 }, new[] { 150, 190, 214, 236, 232, 222 }),
            Jeepney(2, "Punta - Quiapo", new[] { 136, 14, 26, 136, 14, 26 }, new[] { 24, 40, 92, 24, 40, 92 }, new[] { 70, 24, 84, 70, 24, 84 }),
            Jeepney(3, "San Andres Bukid - Herran - Leon Guinto", new[] { 18, 92, 66, 52, 56, 60 }, new[] { 20, 100, 116, 40, 44, 50 }, new[] { 122, 26, 24, 40, 42, 46 }),
            Jeepney(4, "Cubao - Divisoria", new[] { 30, 60, 150, 200, 30, 40 }, new[] { 30, 60, 150, 236, 232, 222 }, new[] { 24, 110, 72, 236, 232, 222 }),
            Jeepney(5, "Parang - Cubao", new[] { 228, 62, 22, 236, 232, 222 }, new[] { 176, 22, 34, 236, 232, 222 }, new[] { 20, 104, 170, 236, 232, 222 }),
            Tricycle(1, new[] { 30, 56, 110, 60, 64, 70 }, new[] { 120, 20, 24, 60, 64, 70 }, new[] { 22, 24, 26, 60, 64, 70 }),
            Tricycle(2, new[] { 10, 122, 58, 232, 232, 226 }, new[] { 24, 84, 170, 232, 232, 226 }, new[] { 236, 186, 30, 232, 232, 226 }),
            Tricycle(3, new[] { 150, 20, 26, 236, 186, 30 }, new[] { 20, 90, 60, 236, 186, 30 }, new[] { 30, 56, 130, 236, 232, 222 })
        };

        public static Model Find(string name) => Array.Find(All, m => m.Name == name);

        private static Model Jeepney(int i, string route, params int[][] paint) =>
            new Model { Name = Prefix + "Jeepney0" + i, Title = "Jeepney " + route, About = "A Manila jeepney. Runs bus lines from the bus depot, " + JeepneySeats + " seats.", Wheels = Four, Paint = paint };
        private static Model Tricycle(int i, params int[][] paint) =>
            new Model { Name = Prefix + "Tricycle0" + i, Title = "Tricycle " + i, About = "A motorcycle with a sidecar. Works as a taxi from the taxi depot, " + TricycleSeats + " seats.", Tricycle = true, Wheels = Three, Paint = paint };
    }
}
