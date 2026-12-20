O21 D0014
O22 D50325050494e464f
O23 D0001
O24 D0000
O25 D1FF0000RedPLA D100FF00LimePLA D10000FFBluePLA D1FFFF00YellowPLA
O26 D0006
O27 D0000
O28 D0001
O29 D0000
O30 D0 D40533333
O30 D1 D41cb3333
O30 D2 D423e0000
O30 D3 D428b3333
O30 D0 D42b76666
O30 D1 D43844ccd
O32 D11 D0002 D0001 D0002
O1 Dfour_color_complex D00000109
M0
T0
;Splice Information:
;-------------------
;       Splice Offset =     0.00mm
;       Autoloading Offset =     0.00mm

;0001   Input: 1  Location:     0.00mm   length     3.30mm 
;0002   Input: 2  Location:     3.30mm   length    22.10mm 
;0003   Input: 3  Location:    25.40mm   length    22.10mm 
;0004   Input: 4  Location:    47.50mm   length    22.10mm 
;0005   Input: 1  Location:    69.60mm   length    22.10mm 
;0006   Input: 2  Location:    91.70mm   length   172.90mm 

;Ping Information:
;-----------------

;------------------------:
; - Process Info/Warnings:
;------------------------:
;Processed file:. 
;No warnings



T0
; total filament used [mm] = 8500.7
; filament used [mm] = 2125.1,2125.2,2125.2,2125.2
; filament used [cm3] = 5.1,5.1,5.1,5.1
; TYPE:Custom
M107
M104 S215 T0 ; set extruder 0 temp
M104 S215 T1 ; set extruder 1 temp
M104 S215 T2 ; set extruder 2 temp
M104 S215 T3 ; set extruder 3 temp
M140 S60 ; set bed temp
M190 S60 ; wait for bed temp
M109 S215 T0 ; wait for extruder 0 temp
M109 S215 T1 ; wait for extruder 1 temp
M109 S215 T2 ; wait for extruder 2 temp
M109 S215 T3 ; wait for extruder 3 temp
G28 ; home all axes
G1 Z0.280 F7200 ;recorded Z=0.28
M107 ; fan off
; [--P2PP-- Color Change] - T0
;CP TOOLCHANGE_START
;TYPE:Skirt
;LAYERHEIGHT 0.2
G1 X10.000 Y10.000 E0.05000 F3600
G1 X20.000 Y10.000 E0.50000 F1800
G1 X20.000 Y20.000 E0.50000
G1 X10.000 Y20.000 E0.50000
G1 X10.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
;TYPE:Prime tower
;LAYERHEIGHT 0.2
;CP FIRST_LAYER_BRIM_START
G1 X230.000 Y10.000 E0.05000 F3600
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP FIRST_LAYER_BRIM_END
;TYPE:Perimeter
;LAYERHEIGHT 0.2
;CP NORMAL
; [--P2PP-- Color Change] - T0
;CP TOOLCHANGE_START
;CP TOOLCHANGE_UNLOAD
G1 F8640 ; correct speed
G1 E-0.80000 F2400 ; retract
G1 X230.000 Y10.000 F8640 ; move to tower
;CP TOOLCHANGE_LOAD
; [--P2PP-- Color Change] - T1
G1 F8640 ; correct speed
G1 E0.80000 F2400 ; prime
;CP TOOLCHANGE_WIPE
;P2PP START Z/E alignment processing
G1 Z0.280 ;>P2PP correct z-moves<
G1 F2400 ; P2PP Correct for speed, top to PURGETOPSPEED
;P2PP END Z/E alignment processing
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
;LAYERHEIGHT 0.2
G1 X50.000 Y50.000 E0.10000 F3600
G1 X150.000 Y50.000 E5.00000
G1 X150.000 Y150.000 E5.00000
G1 X50.000 Y150.000 E5.00000
G1 X50.000 Y50.000 E5.00000
;LAYERHEIGHT 0.4
G1 Z0.400 F7200 ;recorded Z=0.4
;CP TOOLCHANGE_START
;CP TOOLCHANGE_UNLOAD
; [--P2PP-- Color Change] - T1
G1 F8640 ; correct speed
G1 E-0.80000 F2400 ; retract
G1 X230.000 Y10.000 F8640 ; move to tower
;CP TOOLCHANGE_LOAD
; [--P2PP-- Color Change] - T2
G1 F8640 ; correct speed
G1 E0.80000 F2400 ; prime
;CP TOOLCHANGE_WIPE
;P2PP START Z/E alignment processing
G1 Z0.400 ;>P2PP correct z-moves<
G1 F2400 ; P2PP Correct for speed, top to PURGETOPSPEED
;P2PP END Z/E alignment processing
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
G1 X50.000 Y50.000 E0.10000 F3600
G1 X150.000 Y50.000 E5.00000
G1 X150.000 Y150.000 E5.00000
G1 X50.000 Y150.000 E5.00000
G1 X50.000 Y50.000 E5.00000
;LAYERHEIGHT 0.6
G1 Z0.600 F7200 ;recorded Z=0.6
;CP TOOLCHANGE_START
;CP TOOLCHANGE_UNLOAD
; [--P2PP-- Color Change] - T2
G1 F8640 ; correct speed
G1 E-0.80000 F2400 ; retract
G1 X230.000 Y10.000 F8640 ; move to tower
;CP TOOLCHANGE_LOAD
; [--P2PP-- Color Change] - T3
G1 F8640 ; correct speed
G1 E0.80000 F2400 ; prime
;CP TOOLCHANGE_WIPE
;P2PP START Z/E alignment processing
G1 Z0.600 ;>P2PP correct z-moves<
G1 F2400 ; P2PP Correct for speed, top to PURGETOPSPEED
;P2PP END Z/E alignment processing
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
G1 X50.000 Y50.000 E0.10000 F3600
G1 X150.000 Y50.000 E5.00000
G1 X150.000 Y150.000 E5.00000
G1 X50.000 Y150.000 E5.00000
G1 X50.000 Y50.000 E5.00000
;LAYERHEIGHT 0.8
G1 Z0.800 F7200 ;recorded Z=0.8
;CP TOOLCHANGE_START
;CP TOOLCHANGE_UNLOAD
; [--P2PP-- Color Change] - T3
G1 F8640 ; correct speed
G1 E-0.80000 F2400 ; retract
G1 X230.000 Y10.000 F8640 ; move to tower
;CP TOOLCHANGE_LOAD
; [--P2PP-- Color Change] - T0
G1 F8640 ; correct speed
G1 E0.80000 F2400 ; prime
;CP TOOLCHANGE_WIPE
;P2PP START Z/E alignment processing
G1 Z0.800 ;>P2PP correct z-moves<
G1 F2400 ; P2PP Correct for speed, top to PURGETOPSPEED
;P2PP END Z/E alignment processing
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
G1 X50.000 Y50.000 E0.10000 F3600
G1 X150.000 Y50.000 E5.00000
G1 X150.000 Y150.000 E5.00000
G1 X50.000 Y150.000 E5.00000
G1 X50.000 Y50.000 E5.00000
;LAYERHEIGHT 1.0
G1 Z1.000 F7200 ;recorded Z=1.0
;CP TOOLCHANGE_START
;CP TOOLCHANGE_UNLOAD
; [--P2PP-- Color Change] - T0
G1 F8640 ; correct speed
G1 E-0.80000 F2400 ; retract
G1 X230.000 Y10.000 F8640 ; move to tower
;CP TOOLCHANGE_LOAD
; [--P2PP-- Color Change] - T1
G1 F8640 ; correct speed
G1 E0.80000 F2400 ; prime
;CP TOOLCHANGE_WIPE
;P2PP START Z/E alignment processing
G1 Z1.000 ;>P2PP correct z-moves<
G1 F2400 ; P2PP Correct for speed, top to PURGETOPSPEED
;P2PP END Z/E alignment processing
G1 X250.000 Y10.000 E0.50000
G1 X250.000 Y30.000 E0.50000
G1 X230.000 Y30.000 E0.50000
G1 X230.000 Y10.000 E0.50000
;CP TOOLCHANGE_END
G1 X50.000 Y50.000 E0.10000 F3600
G1 X150.000 Y50.000 E5.00000
G1 X150.000 Y150.000 E5.00000
G1 X50.000 Y150.000 E5.00000
G1 X50.000 Y50.000 E5.00000
;TYPE:Custom
M107
G1 Z200.000 F7200 ;recorded Z=200.0
G28 X Y
M104 S0 T0
M104 S0 T1
M104 S0 T2
M104 S0 T3
M140 S0
; EXTRA_CONFIG_VARIABLES
; generated by PrusaSlicer 2.6.0+win64
; estimated printing time (normal mode) = 1h 12m 30s
; filament_settings_id = "PLA;PLA;PLA;PLA"
; single_extruder_multi_material_priming = 0
; wipe_tower_no_sparse_layers = 0
; variable_layer_height = 0
; bed_shape = 0x0,250x0,250x210,0x210
; first_layer_temperature = 215,215,215,215
; first_layer_bed_temperature = 60
; max_print_height = 200
; wipe_tower_x = 230
; wipe_tower_y = 10
; min_skirt_length = 0
; skirts = 0
; wipe_tower_width = 20
; extrusion_width = 0.45
; layer_height = 0.2
; first_layer_height = 0.2
; support_material_synchronize_layers = 0
; support_material = 0
; nozzle_diameter = 0.4
; start_gcode = "G28 ; home all axes\nG1 Z0.280 F7200 ; move to first layer height\nM107 ; fan off\n;P2PP PRINTERPROFILE=50325050494e464f\n;P2PP SPLICEOFFSET=0\n;P2PP MINSPLICE=70\n;P2PP MINSTARTSPLICE=100\n;P2PP EXTRAENDFILAMENT=150\n;P2PP MATERIAL_DEFAULT_0_0_0\n;P2PP MATERIAL_PLA_PLA_2_1_2\nM107"
; extruder_colour = #FF0000;#00FF00;#0000FF;#FFFF00
; filament_colour = #FF0000;#00FF00;#0000FF;#FFFF00
; filament_diameter = 1.75,1.75,1.75,1.75
; filament_type = "PLA";"PLA";"PLA";"PLA"
; retract_length = 0.8,0.8,0.8,0.8
; gcode_flavor = reprap
; use_firmware_retraction = 0
; use_relative_e_distances = 1
; wiping_volumes_matrix = 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
