# The boards behind the glass: ground above, ground below, then the places as (text, ink, share of the height).
# Colours and layout follow Jon's pictures of painted Manila route boards. Used by build_atlas.py and build_signs.py.
BAND = .62
BLACK, WHITE, RED, YELLOW, GREEN, SKY = (22, 20, 20), (244, 242, 234), (188, 20, 28), (250, 206, 24), (40, 160, 78), (120, 196, 226)
BOARDS = [(BLACK, BLACK, [("BACOOD", (252, 226, 26), 1)]),
          (WHITE, YELLOW, [("QUIAPO", RED, .62), ("BARBOSA", BLACK, .38)]),
          (YELLOW, YELLOW, [("SAN ANDRES", BLACK, .62), ("BUKID", RED, .38)]),
          (YELLOW, SKY, [("CUBAO", RED, 1)]),
          (WHITE, GREEN, [("PARANG", BLACK, 1)])]
