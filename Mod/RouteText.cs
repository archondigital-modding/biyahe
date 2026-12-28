using Game.Routes;
using Game.UI;
using Unity.Entities;

namespace Biyahe
{
    /// <summary>
    /// Called by Write Everywhere from the layouts, by name (&amp;Biyahe.RouteText;Side). The entity is the jeepney.
    /// A line that still has the game's own name ("Bus Line 3") does not count: the painted route stays.
    /// </summary>
    public static class RouteText
    {
        private static NameSystem names;

        public static string Side(Entity vehicle) => RouteName.Side(LineName(vehicle));
        public static string Board(Entity vehicle) => RouteName.Board(LineName(vehicle));
        /// <summary>1 when there is a route to show, 0 to leave the painted one alone.</summary>
        public static float Shown(Entity vehicle) => RouteName.HasText(LineName(vehicle)) ? 1f : 0f;

        private static string LineName(Entity vehicle)
        {
            var world = World.DefaultGameObjectInjectionWorld;
            if (world == null) return "";
            var em = world.EntityManager;
            if (!em.Exists(vehicle) || !em.HasComponent<CurrentRoute>(vehicle)) return "";
            var line = em.GetComponentData<CurrentRoute>(vehicle).m_Route;
            if (line == Entity.Null || !em.Exists(line)) return "";
            if (names == null) names = world.GetExistingSystemManaged<NameSystem>();
            return names != null && names.TryGetCustomName(line, out var name) ? name ?? "" : "";
        }
    }
}
