using System;
using System.Text;

namespace Biyahe
{
    /// <summary>Turns the name a player gives a line into what is written on the jeepney. No game code in here, so it can be tested on its own.</summary>
    public static class RouteName
    {
        /// <summary>
        /// The long sign on the sides: the name as typed, in capitals. "Cubao - Divisoria" becomes "CUBAO  -  DIVISORIA".
        /// The whole route is written: "Cubao - Quiapo | Lawton" becomes "CUBAO  -  QUIAPO  -  LAWTON", the bar drawn as a dash.
        /// </summary>
        public static string Side(string name)
        {
            var s = Clean(Whole(name));
            var o = new StringBuilder();
            for (int i = 0; i < s.Length; i++)
            {
                // A dash with spaces around it separates two places: give it room. A dash inside a word stays as it is.
                if (IsDash(s[i]) && i > 0 && i < s.Length - 1 && s[i - 1] == ' ' && s[i + 1] == ' ') { o.Append(' ').Append(s[i]).Append(' '); }
                else o.Append(s[i]);
            }
            return o.ToString();
        }

        /// <summary>
        /// The small signboard behind the windscreen: whatever follows a |, or else the first place in the name.
        /// "Cubao - Divisoria" gives "CUBAO". "Cubao - Divisoria | Quiapo" gives "QUIAPO".
        /// </summary>
        public static string Board(string name)
        {
            name = name ?? "";
            int bar = name.IndexOf('|');
            if (bar >= 0) { var own = Clean(name.Substring(bar + 1)); if (own.Length > 0) return own; name = name.Substring(0, bar); }
            name = name.Trim();
            int end = name.Length;
            for (int i = 1; i < name.Length - 1; i++)
            {
                bool dash = IsDash(name[i]) && name[i - 1] == ' ' && name[i + 1] == ' ';
                bool gap = name[i] == ' ' && name[i + 1] == ' ';
                if (dash || gap || name[i] == ',' || name[i] == '\u00B7' || name[i] == '/') { end = i; break; }
            }
            return Clean(name.Substring(0, end));
        }

        public static bool HasText(string name) => Side(name).Length > 0;

        private static bool IsDash(char c) => c == '-' || c == '\u2013' || c == '\u2014';
        private static string Whole(string s)
        {
            s = s ?? ""; int i = s.IndexOf('|'); if (i < 0) return s;
            string a = s.Substring(0, i).Trim(), b = s.Substring(i + 1).Replace('|', ' ').Trim();
            return a.Length == 0 ? "" : b.Length == 0 ? a : a + " - " + b;
        }

        /// <summary>Capitals, trimmed. Two or more spaces are the player's own gap between places, kept as three.</summary>
        private static string Clean(string s)
        {
            var o = new StringBuilder(); int spaces = 0;
            foreach (char c in s.Trim())
            {
                if (char.IsControl(c)) continue;
                if (char.IsWhiteSpace(c)) { spaces++; continue; }
                if (spaces > 0) { o.Append(' ', spaces == 1 ? 1 : 3); spaces = 0; }
                o.Append(char.ToUpperInvariant(c));
            }
            return o.ToString();
        }
    }
}
