; rectangle: 78 x 54 mm (outline only)
; X 0.70..78.70, Y 1.18..55.18 (centred on the card area X 0.7..78.7, Y 3.0..53.35)
; machine limits: X 0..78.7, Y -1..65
G28
G90
G21
M5

G0 X0.70 Y1.18 F4000
M3
G1 X78.70 Y1.18 F3000
G1 X78.70 Y55.18
G1 X0.70 Y55.18
G1 X0.70 Y1.18
M5
M02
