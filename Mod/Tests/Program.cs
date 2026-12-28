using System;
using Biyahe;
int bad = 0;
void Is(string got, string want, string what) { if (got != want) { bad++; Console.WriteLine($"FAIL {what}: \"{got}\" instead of \"{want}\""); } }
Is(RouteName.Side("Cubao - Divisoria"), "CUBAO  -  DIVISORIA", "side");
Is(RouteName.Board("Cubao - Divisoria"), "CUBAO", "board, first place");
Is(RouteName.Board("Cubao - Divisoria | Quiapo"), "QUIAPO", "board, own text");
Is(RouteName.Side("Cubao - Divisoria | Quiapo"), "CUBAO  -  DIVISORIA  -  QUIAPO", "side has the whole route");
Is(RouteName.Side("San Andres Bukid  Herran  Leon Guinto"), "SAN ANDRES BUKID   HERRAN   LEON GUINTO", "gaps kept");
Is(RouteName.Board("San Andres Bukid  Herran  Leon Guinto"), "SAN ANDRES BUKID", "board stops at gap");
Is(RouteName.Side("Parang – Cubao  Stop & Shop"), "PARANG  –  CUBAO   STOP & SHOP", "long dash");
Is(RouteName.Board("Parang – Cubao  Stop & Shop"), "PARANG", "board, long dash");
Is(RouteName.Board("Punta·Quiapo (Barbosa) via Sta.Mesa"), "PUNTA", "board, dot");
Is(RouteName.Side("Las Piñas - Zapote"), "LAS PIÑAS  -  ZAPOTE", "ñ");
Is(RouteName.Side("Ayala-Edsa"), "AYALA-EDSA", "dash inside a name"); Is(RouteName.Board("Ayala-Edsa"), "AYALA-EDSA", "dash inside a name, board");
Is(RouteName.Side(null), "", "none"); Is(RouteName.Board(""), "", "empty"); Is(RouteName.Side("   "), "", "spaces"); Is(RouteName.HasText("  | x").ToString(), "False", "board only leaves the paint");
Is(RouteName.Side("Cubao |"), "CUBAO", "side, nothing after the bar"); Is(RouteName.Board("Cubao |"), "CUBAO", "empty board text"); Is(RouteName.Board("A"), "A", "one letter"); Is(RouteName.Board("-"), "-", "only a dash");
Console.WriteLine(bad == 0 ? "all passed" : bad + " failed"); return bad;
