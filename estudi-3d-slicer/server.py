import http.server, json, os, re, struct, tempfile, pathlib, subprocess, threading, zipfile, time, math, sys
from urllib.parse import urlparse
ROOT=pathlib.Path('/opt/creality/squashfs-root')
ORIGIN='https://estudi-3d-pro-neo.onrender.com'
MACHINE='Creality K2 SE 0.4 nozzle'
PROCESS='0.20mm Standard @Creality K2 SE 0.4 nozzle'
MATERIALS={'PLA':'Generic PLA','PETG':'Generic PETG','PLA_SOLID':'Generic PLA · solid','PETG_SOLID':'Generic PETG · solid'}
LOCK=threading.Lock()
STATUS={'ready':False,'state':'Iniciant prova del laminador','materials':[],'profile':'Creality Print v7.3.0 / K2 SE 0.4 nozzle'}
last_jobs=[]
import hashlib, secrets
JOBS={}
JOB_KEYS={}
JOB_LOCK=threading.Lock()
JOB_TTL=3600
SLICE_TIMEOUT=None
JOB_BUDGET=64*1024*1024
# Official profiles from CrealityOfficial/CrealityPrint tag v7.3.0, inheritance resolved.
# Retain vendor macros and machine/material settings, do not synthesize G-code.
OFFICIAL=json.loads("{\"machine\":{\"type\":\"machine\",\"name\":\"Creality K2 SE 0.4 nozzle\",\"from\":\"system\",\"instantiation\":\"true\",\"printer_technology\":\"FFF\",\"deretraction_speed\":\"30\",\"extruder_colour\":\"#FCE94F\",\"extruder_offset\":\"0x0\",\"gcode_flavor\":\"klipper\",\"silent_mode\":\"0\",\"support_chamber_temp_control\":\"0\",\"support_air_filtration\":\"0\",\"machine_max_acceleration_e\":\"5000\",\"machine_max_acceleration_extruding\":\"20000\",\"machine_max_acceleration_retracting\":\"5000\",\"machine_max_acceleration_x\":\"20000\",\"machine_max_acceleration_y\":\"20000\",\"machine_max_acceleration_z\":\"500\",\"machine_max_speed_e\":\"100\",\"machine_max_speed_x\":\"800\",\"machine_max_speed_y\":\"800\",\"machine_max_speed_z\":\"30\",\"machine_max_jerk_e\":\"10\",\"machine_max_jerk_x\":\"20\",\"machine_max_jerk_y\":\"20\",\"machine_max_jerk_z\":\"5\",\"machine_min_extruding_rate\":\"0,0\",\"machine_min_travel_rate\":\"0,0\",\"max_layer_height\":\"0.3\",\"min_layer_height\":\"0.08\",\"printable_height\":\"245\",\"extruder_clearance_radius\":\"65\",\"extruder_clearance_height_to_rod\":\"45\",\"extruder_clearance_height_to_lid\":\"101\",\"nozzle_diameter\":[\"0.4\"],\"printer_settings_id\":\"\",\"printer_variant\":\"0.4\",\"retraction_minimum_travel\":\"1\",\"retract_before_wipe\":\"0\",\"retract_when_changing_layer\":\"1\",\"retraction_length\":\"0.8\",\"retract_length_toolchange\":\"0\",\"z_hop\":\"0.4\",\"retract_restart_extra\":\"0\",\"retract_restart_extra_toolchange\":\"0\",\"retraction_speed\":\"30\",\"single_extruder_multi_material\":\"1\",\"change_filament_gcode\":\"G2 Z{z_after_toolchange + 0.4} I0.86 J0.86 P1 F10000 ; spiral lift a little from second lift\\nG1 X42 Y180 F30000\\nG1 Z{z_after_toolchange} F600\",\"wipe\":\"1\",\"z_hop_types\":\"Slope Lift\",\"before_layer_change_gcode\":\";BEFORE_LAYER_CHANGE\\n;[layer_z]\\nG92 E0\\n\",\"default_print_profile\":\"0.20mm Standard @Creality K2 SE 0.4 nozzle\",\"machine_start_gcode\":\"M140 S0\\nM104 S0 \\nSTART_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer] BED_TEMP=[bed_temperature_initial_layer_single]\\nT[initial_no_support_extruder]\\nM104 S[nozzle_temperature_initial_layer]\\nM204 S2000\\nG1 Z3 F600\\nM83\\nG1 Y150 F12000\\nG1 X0 F12000\\nG1 Z0.2 F600\\nG1 X0 Y150 F6000\\nG1 E0.8 F300\\nG1 X0 Y0 E9 F{filament_max_volumetric_speed[initial_extruder]/0.3*60}\\nG1 X150 Y0 E9 F{filament_max_volumetric_speed[initial_extruder]/0.3*60}\\nG92 E0\\nG1 Z1 F600\",\"machine_end_gcode\":\"END_PRINT\",\"machine_max_acceleration_travel\":\"20000\",\"machine_pause_gcode\":\"PAUSE\",\"default_filament_profile\":[\"Hyper PLA @Creality K2 SE 0.4 nozzle\"],\"bed_exclude_area\":\"0x0\",\"layer_change_gcode\":\";AFTER_LAYER_CHANGE\\n;[layer_z]\",\"scan_first_layer\":\"0\",\"nozzle_type\":\"hardened_steel\",\"auxiliary_fan\":\"0\",\"printer_model\":\"Creality K2 SE\",\"printer_structure\":\"undefine\",\"bbl_use_printhost\":\"0\",\"bed_mesh_max\":\"99999,99999\",\"bed_mesh_min\":\"-99999,-99999\",\"bed_mesh_probe_distance\":\"50,50\",\"best_object_pos\":\"0.5,0.5\",\"cooling_tube_length\":\"0\",\"cooling_tube_retraction\":\"0\",\"creality_flush_time\":\"135\",\"disable_m73\":\"0\",\"emit_machine_limits_to_gcode\":\"1\",\"enable_filament_ramming\":\"0\",\"extra_loading_move\":\"0\",\"fan_kickstart\":\"0\",\"fan_speedup_overhangs\":\"1\",\"fan_speedup_time\":\"0\",\"high_current_on_filament_swap\":\"0\",\"host_type\":\"octoprint\",\"machine_LED_light_exist\":\"1\",\"machine_load_filament_time\":\"135\",\"machine_platform_motion_enable\":\"1\",\"machine_unload_filament_time\":\"0\",\"manual_filament_change\":\"0\",\"nozzle_hrc\":\"0\",\"nozzle_volume\":\"178\",\"parking_pos_retraction\":\"0\",\"preferred_orientation\":\"0\",\"prime_tower_position_type\":\"Middle Upper\",\"printable_area\":\"0x0,220x0,220x215,0x215\",\"printhost_authorization_type\":\"key\",\"printhost_ssl_ignore_revoke\":\"0\",\"purge_in_prime_tower\":\"0\",\"support_multi_bed_types\":\"1\",\"thumbnails\":\"96x96,300x300\",\"thumbnails_format\":\"PNG\",\"time_cost\":\"0\",\"use_firmware_retraction\":\"0\",\"use_relative_e_distances\":\"1\",\"z_offset\":\"0\",\"retract_lift_above\":\"0\",\"retract_lift_below\":\"244\",\"retract_lift_enforce\":\"All Surfaces\",\"wipe_distance\":\"2\",\"setting_id\":\"79805\"},\"process\":{\"type\":\"process\",\"name\":\"0.20mm Standard @Creality K2 SE 0.4 nozzle\",\"from\":\"system\",\"instantiation\":\"true\",\"adaptive_layer_height\":\"0\",\"reduce_crossing_wall\":\"0\",\"bridge_flow\":\"0.9\",\"bridge_speed\":\"20\",\"brim_width\":\"5\",\"compatible_printers\":[\"Creality K2 SE 0.4 nozzle\"],\"print_sequence\":\"by layer\",\"default_acceleration\":\"10000\",\"bridge_no_support\":\"0\",\"elefant_foot_compensation\":\"0.15\",\"outer_wall_line_width\":\"0.42\",\"outer_wall_speed\":\"200\",\"line_width\":\"0.42\",\"infill_direction\":\"45\",\"sparse_infill_density\":\"15%\",\"sparse_infill_pattern\":\"grid\",\"initial_layer_line_width\":\"0.5\",\"initial_layer_print_height\":\"0.2\",\"initial_layer_speed\":\"60\",\"gap_infill_speed\":\"250\",\"infill_combination\":\"0\",\"sparse_infill_line_width\":\"0.45\",\"infill_wall_overlap\":\"30%\",\"sparse_infill_speed\":\"270\",\"interface_shells\":\"0\",\"detect_overhang_wall\":\"1\",\"reduce_infill_retraction\":\"1\",\"filename_format\":\"{input_filename_base}_{filament_type[initial_tool]}_{print_time}.gcode\",\"wall_loops\":\"2\",\"inner_wall_line_width\":\"0.45\",\"inner_wall_speed\":\"300\",\"print_settings_id\":\"\",\"raft_layers\":\"0\",\"seam_position\":\"aligned\",\"skirt_distance\":\"2\",\"skirt_height\":\"1\",\"minimum_sparse_infill_area\":\"15\",\"internal_solid_infill_line_width\":\"0.42\",\"internal_solid_infill_speed\":\"250\",\"spiral_mode\":\"0\",\"standby_temperature_delta\":\"-5\",\"enable_support\":\"0\",\"support_filament\":\"0\",\"support_line_width\":\"0.42\",\"support_interface_filament\":\"0\",\"support_on_build_plate_only\":\"0\",\"support_top_z_distance\":\"0.2\",\"support_interface_loop_pattern\":\"0\",\"support_interface_top_layers\":\"2\",\"support_interface_spacing\":\"0.5\",\"support_interface_speed\":\"80\",\"support_base_pattern\":\"rectilinear\",\"support_base_pattern_spacing\":\"2.5\",\"support_speed\":\"150\",\"support_threshold_angle\":\"30\",\"support_object_xy_distance\":\"0.35\",\"detect_thin_wall\":\"0\",\"top_surface_line_width\":\"0.42\",\"top_surface_speed\":\"150\",\"travel_speed\":\"500\",\"enable_prime_tower\":\"1\",\"prime_tower_width\":\"35\",\"xy_hole_compensation\":\"0\",\"xy_contour_compensation\":\"0\",\"max_travel_detour_distance\":\"0\",\"bottom_surface_pattern\":\"monotonic\",\"bottom_shell_layers\":\"3\",\"bottom_shell_thickness\":\"0\",\"brim_object_gap\":\"0.1\",\"compatible_printers_condition\":\"\",\"top_surface_acceleration\":\"2000\",\"draft_shield\":\"disabled\",\"enable_arc_fitting\":\"1\",\"wall_infill_order\":\"inner wall/outer wall/infill\",\"initial_layer_acceleration\":\"1000\",\"travel_acceleration\":\"10000\",\"inner_wall_acceleration\":\"5000\",\"ironing_flow\":\"10%\",\"ironing_spacing\":\"0.15\",\"ironing_speed\":\"30\",\"ironing_type\":\"no ironing\",\"layer_height\":\"0.2\",\"overhang_1_4_speed\":\"0\",\"overhang_2_4_speed\":\"50\",\"overhang_3_4_speed\":\"25\",\"overhang_4_4_speed\":\"10\",\"skirt_loops\":\"0\",\"resolution\":\"0.012\",\"support_type\":\"normal(auto)\",\"support_style\":\"default\",\"support_interface_bottom_layers\":\"2\",\"tree_support_branch_angle\":\"45\",\"tree_support_wall_count\":\"0\",\"top_surface_pattern\":\"monotonicline\",\"top_shell_layers\":\"5\",\"top_shell_thickness\":\"0.8\",\"initial_layer_infill_speed\":\"60\",\"wipe_tower_no_sparse_layers\":\"0\",\"setting_id\":\"GP004\",\"accel_to_decel_enable\":\"1\",\"accel_to_decel_factor\":\"50\",\"acceleration_limit_mess_enable\":\"0\",\"ai_infill\":\"0\",\"alternate_extra_wall\":\"0\",\"bottom_solid_infill_flow_ratio\":\"1\",\"bridge_acceleration\":\"50%\",\"bridge_angle\":\"0\",\"bridge_density\":\"100%\",\"brim_ears_detection_length\":\"1\",\"brim_ears_max_angle\":\"125\",\"brim_type\":\"auto_brim\",\"counterbore_hole_bridging\":\"none\",\"default_jerk\":\"10\",\"detect_narrow_internal_solid_infill\":\"1\",\"dont_filter_internal_bridges\":\"disabled\",\"elefant_foot_compensation_layers\":\"1\",\"enable_overhang_speed\":\"1\",\"enforce_support_layers\":\"0\",\"ensure_vertical_shell_thickness\":\"ensure_all\",\"exclude_object\":\"1\",\"extra_perimeters_on_overhangs\":\"0\",\"filter_out_gap_fill\":\"0\",\"flush_into_infill\":\"0\",\"flush_into_objects\":\"0\",\"flush_into_support\":\"1\",\"fuzzy_skin\":\"none\",\"fuzzy_skin_first_layer\":\"0\",\"fuzzy_skin_point_distance\":\"0.8\",\"fuzzy_skin_thickness\":\"0.3\",\"gap_fill_target\":\"everywhere\",\"gcode_add_line_number\":\"0\",\"gcode_comments\":\"0\",\"gcode_label_objects\":\"1\",\"hole_to_polyhole\":\"0\",\"hole_to_polyhole_threshold\":\"0.01\",\"hole_to_polyhole_twisted\":\"1\",\"independent_support_layer_height\":\"1\",\"infill_anchor\":\"400%\",\"infill_anchor_max\":\"20\",\"infill_jerk\":\"10\",\"initial_layer_jerk\":\"10\",\"initial_layer_min_bead_width\":\"85%\",\"initial_layer_travel_speed\":\"100%\",\"inner_wall_jerk\":\"10\",\"internal_bridge_flow\":\"0.95\",\"internal_bridge_speed\":\"150%\",\"internal_solid_infill_acceleration\":\"100%\",\"internal_solid_infill_pattern\":\"monotonic\",\"ironing_angle\":\"90\",\"ironing_pattern\":\"zig-zag\",\"ironing_support_layer\":\"0\",\"is_infill_first\":\"0\",\"make_overhang_printable\":\"0\",\"make_overhang_printable_angle\":\"55\",\"make_overhang_printable_hole_size\":\"0\",\"material_flow_dependent_temperature\":\"0\",\"material_flow_temp_graph\":\"[[3.0,210],[10.0,220],[12.0,230]]\",\"max_bridge_length\":\"10\",\"max_volumetric_extrusion_rate_slope\":\"0\",\"max_volumetric_extrusion_rate_slope_segment_length\":\"3\",\"min_bead_width\":\"85%\",\"min_feature_size\":\"25%\",\"min_length_factor\":\"0.5\",\"min_width_top_surface\":\"300%\",\"minimum_support_area\":\"5\",\"mmu_segmented_region_interlocking_depth\":\"0\",\"mmu_segmented_region_max_width\":\"0\",\"only_one_wall_first_layer\":\"0\",\"only_one_wall_top\":\"1\",\"ooze_prevention\":\"0\",\"outer_wall_acceleration\":\"5000\",\"outer_wall_jerk\":\"8\",\"overhang_reverse\":\"0\",\"overhang_reverse_internal_only\":\"0\",\"overhang_reverse_threshold\":\"50%\",\"overhang_speed_classic\":\"0\",\"precise_outer_wall\":\"0\",\"prime_tower_brim_width\":\"3\",\"prime_tower_enhance_type\":\"chamfer\",\"prime_volume\":\"45\",\"print_flow_ratio\":\"1\",\"print_order\":\"default\",\"raft_contact_distance\":\"0.1\",\"raft_expansion\":\"1.5\",\"raft_first_layer_density\":\"90%\",\"raft_first_layer_expansion\":\"2\",\"role_based_wipe_speed\":\"1\",\"scarf_angle_threshold\":\"155\",\"scarf_joint_flow_ratio\":\"1\",\"scarf_joint_speed\":\"100%\",\"scarf_overhang_threshold\":\"40%\",\"seam_gap\":\"10%\",\"seam_slope_conditional\":\"0\",\"seam_slope_entire_loop\":\"0\",\"seam_slope_inner_walls\":\"0\",\"seam_slope_min_length\":\"20\",\"seam_slope_start_height\":\"0\",\"seam_slope_steps\":\"10\",\"seam_slope_type\":\"none\",\"single_extruder_multi_material_priming\":\"0\",\"skirt_speed\":\"50\",\"slice_closing_radius\":\"0.049\",\"slicing_mode\":\"regular\",\"slow_down_layers\":\"0\",\"slowdown_for_curled_perimeters\":\"0\",\"small_area_infill_flow_compensation\":\"0\",\"small_area_infill_flow_compensation_model\":\"0,0;\\\"\\\\n0.2,0.4444\\\";\\\"\\\\n0.4,0.6145\\\";\\\"\\\\n0.6,0.7059\\\";\\\"\\\\n0.8,0.7619\\\";\\\"\\\\n1.5,0.8571\\\";\\\"\\\\n2,0.8889\\\";\\\"\\\\n3,0.9231\\\";\\\"\\\\n5,0.9520\\\";\\\"\\\\n10,1\\\"\",\"small_perimeter_speed\":\"50%\",\"small_perimeter_threshold\":\"0\",\"solid_infill_filament\":\"0\",\"sparse_infill_acceleration\":\"100%\",\"sparse_infill_filament\":\"0\",\"speed_limit_to_height_enable\":\"0\",\"spiral_mode_max_xy_smoothing\":\"200%\",\"spiral_mode_smooth\":\"0\",\"staggered_inner_seams\":\"1\",\"support_angle\":\"0\",\"support_bottom_interface_spacing\":\"0.5\",\"support_bottom_z_distance\":\"0.2\",\"support_critical_regions_only\":\"0\",\"support_expansion\":\"0\",\"support_interface_not_for_body\":\"1\",\"support_interface_pattern\":\"auto\",\"support_remove_small_overhang\":\"1\",\"support_xy_overrides_z\":\"xy_overrides_z\",\"thick_bridges\":\"0\",\"thick_internal_bridges\":\"1\",\"timelapse_type\":\"0\",\"top_solid_infill_flow_ratio\":\"1\",\"top_surface_jerk\":\"10\",\"travel_jerk\":\"10\",\"travel_speed_z\":\"0\",\"tree_support_adaptive_layer_height\":\"1\",\"tree_support_angle_slow\":\"25\",\"tree_support_auto_brim\":\"1\",\"tree_support_branch_angle_organic\":\"40\",\"tree_support_branch_diameter\":\"2\",\"tree_support_branch_diameter_angle\":\"5\",\"tree_support_branch_diameter_double_wall\":\"3\",\"tree_support_branch_diameter_organic\":\"2\",\"tree_support_branch_distance\":\"5\",\"tree_support_branch_distance_organic\":\"1\",\"tree_support_brim_width\":\"3\",\"tree_support_tip_diameter\":\"0.8\",\"tree_support_top_rate\":\"30%\",\"wall_direction\":\"auto\",\"wall_distribution_count\":\"1\",\"wall_filament\":\"0\",\"wall_generator\":\"classic\",\"wall_sequence\":\"inner wall/outer wall\",\"wall_transition_angle\":\"10\",\"wall_transition_filter_deviation\":\"25%\",\"wall_transition_length\":\"100%\",\"wipe_before_external_loop\":\"0\",\"wipe_on_loops\":\"0\",\"wipe_speed\":\"80%\",\"wipe_tower_bridging\":\"10\",\"wipe_tower_cone_angle\":\"0\",\"wipe_tower_extra_spacing\":\"100%\",\"wipe_tower_rotation_angle\":\"0\",\"wiping_volumes_extruders\":\"70,70,70,70,70,70,70,70,70,70\"},\"PLA\":{\"type\":\"filament\",\"name\":\"Generic PLA @Creality K2 SE 0.4 nozzle\",\"from\":\"system\",\"instantiation\":\"true\",\"cool_plate_temp\":\"60\",\"eng_plate_temp\":\"50\",\"hot_plate_temp\":\"60\",\"textured_plate_temp\":\"60\",\"cool_plate_temp_initial_layer\":\"60\",\"eng_plate_temp_initial_layer\":\"50\",\"hot_plate_temp_initial_layer\":\"60\",\"textured_plate_temp_initial_layer\":\"60\",\"overhang_fan_threshold\":\"50%\",\"overhang_fan_speed\":\"100\",\"slow_down_for_layer_cooling\":\"1\",\"close_fan_the_first_x_layers\":\"1\",\"filament_end_gcode\":[\"; filament end gcode \\n\"],\"filament_flow_ratio\":\"0.95\",\"reduce_fan_stop_start_freq\":\"1\",\"fan_cooling_layer_time\":\"100\",\"filament_cost\":\"20\",\"filament_density\":\"1.24\",\"filament_deretraction_speed\":\"40\",\"filament_diameter\":\"1.75\",\"filament_max_volumetric_speed\":\"14\",\"filament_minimal_purge_on_wipe_tower\":\"15\",\"filament_retraction_minimum_travel\":\"nil\",\"filament_retract_before_wipe\":\"80%\",\"filament_retract_when_changing_layer\":\"nil\",\"filament_retraction_length\":\"nil\",\"filament_z_hop\":\"nil\",\"filament_z_hop_types\":\"nil\",\"filament_retract_restart_extra\":\"nil\",\"filament_retraction_speed\":\"40\",\"filament_settings_id\":[\"\"],\"filament_soluble\":\"0\",\"filament_type\":[\"PLA\"],\"filament_vendor\":[\"Generic\"],\"filament_wipe\":\"nil\",\"filament_wipe_distance\":\"nil\",\"bed_type\":[\"Cool Plate\"],\"nozzle_temperature_initial_layer\":\"220\",\"full_fan_speed_layer\":\"0\",\"fan_max_speed\":\"100\",\"fan_min_speed\":\"100\",\"slow_down_min_speed\":\"20\",\"slow_down_layer_time\":\"10\",\"filament_start_gcode\":[\"; filament start gcode\\n{if (position[2] > first_layer_height) }\\nM104 S[nozzle_temperature]\\n{else} \\nM104 S[first_layer_temperature]\\n{endif}\"],\"nozzle_temperature\":\"220\",\"temperature_vitrification\":\"60\",\"filament_adhesiveness_category\":[\"100\"],\"nozzle_temperature_range_low\":\"190\",\"nozzle_temperature_range_high\":\"240\",\"additional_cooling_fan_speed\":\"0\",\"filament_id\":\"00001\",\"setting_id\":\"GFSA04\",\"activate_air_filtration\":\"0\",\"activate_chamber_temp_control\":\"0\",\"chamber_temperature\":\"0\",\"compatible_printers\":[\"Creality K2 SE 0.4 nozzle\"],\"complete_print_exhaust_fan_speed\":\"80\",\"cool_cds_fan_start_at_height\":\"0.5\",\"cool_special_cds_fan_speed\":\"0\",\"customized_plate_temp\":\"0\",\"customized_plate_temp_initial_layer\":\"0\",\"default_filament_colour\":\"\\\"\\\"\",\"during_print_exhaust_fan_speed\":\"60\",\"enable_overhang_bridge_fan\":\"1\",\"enable_pressure_advance\":\"1\",\"enable_special_area_additional_cooling_fan\":\"0\",\"epoxy_resin_plate_temp\":\"60\",\"epoxy_resin_plate_temp_initial_layer\":\"60\",\"filament_cooling_final_speed\":\"3.4\",\"filament_cooling_initial_speed\":\"2.2\",\"filament_cooling_moves\":\"4\",\"filament_is_support\":\"0\",\"filament_load_time\":\"0\",\"filament_loading_speed\":\"28\",\"filament_loading_speed_start\":\"3\",\"filament_multitool_ramming\":\"0\",\"filament_multitool_ramming_flow\":\"10\",\"filament_multitool_ramming_volume\":\"10\",\"filament_notes\":\"\\\"\\\"\",\"filament_ramming_parameters\":\"\\\"120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6\\\"\",\"filament_retract_lift_above\":\"nil\",\"filament_retract_lift_below\":\"nil\",\"filament_retract_lift_enforce\":\"nil\",\"filament_shrink\":\"100%\",\"filament_toolchange_delay\":\"0\",\"filament_unload_time\":\"0\",\"filament_unloading_speed\":\"90\",\"filament_unloading_speed_start\":\"100\",\"material_flow_dependent_temperature\":\"0\",\"material_flow_temp_graph\":\"[[1.0,200],[1.2,200],[1.3,220]]\",\"pressure_advance\":\"0.04\",\"required_nozzle_HRC\":\"0\",\"support_material_interface_fan_speed\":\"-1\"},\"PETG\":{\"type\":\"filament\",\"name\":\"Generic PETG @Creality K2 SE 0.4 nozzle\",\"from\":\"system\",\"instantiation\":\"true\",\"filament_adhesiveness_category\":[\"300\"],\"cool_plate_temp\":\"80\",\"eng_plate_temp\":\"0\",\"hot_plate_temp\":\"80\",\"textured_plate_temp\":\"80\",\"cool_plate_temp_initial_layer\":\"80\",\"eng_plate_temp_initial_layer\":\"0\",\"hot_plate_temp_initial_layer\":\"80\",\"textured_plate_temp_initial_layer\":\"80\",\"overhang_fan_threshold\":\"25%\",\"overhang_fan_speed\":\"90\",\"slow_down_for_layer_cooling\":\"1\",\"close_fan_the_first_x_layers\":\"3\",\"filament_end_gcode\":[\"; filament end gcode \\n\"],\"filament_flow_ratio\":\"0.95\",\"reduce_fan_stop_start_freq\":\"1\",\"fan_cooling_layer_time\":\"35\",\"filament_cost\":\"14\",\"filament_density\":\"1.24\",\"filament_deretraction_speed\":\"nil\",\"filament_diameter\":\"1.75\",\"filament_max_volumetric_speed\":\"12\",\"filament_minimal_purge_on_wipe_tower\":\"15\",\"filament_retraction_minimum_travel\":\"nil\",\"filament_retract_before_wipe\":\"80%\",\"filament_retract_when_changing_layer\":\"nil\",\"filament_retraction_length\":\"1.2\",\"filament_z_hop\":\"nil\",\"filament_z_hop_types\":\"nil\",\"filament_retract_restart_extra\":\"nil\",\"filament_retraction_speed\":\"nil\",\"filament_settings_id\":[\"\"],\"filament_soluble\":\"0\",\"filament_type\":[\"PETG\"],\"filament_vendor\":[\"Generic\"],\"filament_wipe\":\"nil\",\"filament_wipe_distance\":\"nil\",\"bed_type\":[\"Cool Plate\"],\"nozzle_temperature_initial_layer\":\"250\",\"full_fan_speed_layer\":\"0\",\"fan_max_speed\":\"90\",\"fan_min_speed\":\"40\",\"slow_down_min_speed\":\"20\",\"slow_down_layer_time\":\"12\",\"filament_start_gcode\":[\"; filament start gcode\\n{if (position[2] > first_layer_height) }\\nM104 S[nozzle_temperature]\\n{else} \\nM104 S[first_layer_temperature]\\n{endif}\"],\"nozzle_temperature\":\"250\",\"temperature_vitrification\":\"80\",\"filament_id\":\"00003\",\"setting_id\":\"GFSA04\",\"activate_air_filtration\":\"0\",\"activate_chamber_temp_control\":\"0\",\"additional_cooling_fan_speed\":\"0\",\"chamber_temperature\":\"0\",\"compatible_printers\":[\"Creality K2 SE 0.4 nozzle\"],\"complete_print_exhaust_fan_speed\":\"80\",\"cool_cds_fan_start_at_height\":\"0.5\",\"cool_special_cds_fan_speed\":\"0\",\"customized_plate_temp\":\"0\",\"customized_plate_temp_initial_layer\":\"0\",\"default_filament_colour\":\"\\\"\\\"\",\"during_print_exhaust_fan_speed\":\"60\",\"enable_overhang_bridge_fan\":\"1\",\"enable_pressure_advance\":\"1\",\"enable_special_area_additional_cooling_fan\":\"0\",\"epoxy_resin_plate_temp\":\"80\",\"epoxy_resin_plate_temp_initial_layer\":\"80\",\"filament_cooling_final_speed\":\"3.4\",\"filament_cooling_initial_speed\":\"2.2\",\"filament_cooling_moves\":\"4\",\"filament_is_support\":\"0\",\"filament_load_time\":\"0\",\"filament_loading_speed\":\"28\",\"filament_loading_speed_start\":\"3\",\"filament_multitool_ramming\":\"0\",\"filament_multitool_ramming_flow\":\"10\",\"filament_multitool_ramming_volume\":\"10\",\"filament_notes\":\"\\\"\\\"\",\"filament_ramming_parameters\":\"\\\"120 100 6.6 6.8 7.2 7.6 7.9 8.2 8.7 9.4 9.9 10.0| 0.05 6.6 0.45 6.8 0.95 7.8 1.45 8.3 1.95 9.7 2.45 10 2.95 7.6 3.45 7.6 3.95 7.6 4.45 7.6 4.95 7.6\\\"\",\"filament_retract_lift_above\":\"nil\",\"filament_retract_lift_below\":\"nil\",\"filament_retract_lift_enforce\":\"nil\",\"filament_shrink\":\"100%\",\"filament_toolchange_delay\":\"0\",\"filament_unload_time\":\"0\",\"filament_unloading_speed\":\"90\",\"filament_unloading_speed_start\":\"100\",\"material_flow_dependent_temperature\":\"0\",\"material_flow_temp_graph\":\"[[1.0,240],[1.2,240],[1.3,250]]\",\"nozzle_temperature_range_high\":\"270\",\"nozzle_temperature_range_low\":\"220\",\"pressure_advance\":\"0.08\",\"required_nozzle_HRC\":\"0\",\"support_material_interface_fan_speed\":\"-1\"}}")
MAX_TRIANGLES=600_000
MAX=84+50*MAX_TRIANGLES
CHUNK_SIZE=512*1024
UPLOAD_TTL=1800
UPLOADS={}
UPLOAD_LOCK=threading.Lock()

def profile_root():
    for p in ROOT.rglob(MACHINE+'.json'):
        if p.parent.name=='machine' and p.parent.parent.name=='Creality': return p.parent.parent
    raise RuntimeError('No hi ha perfil oficial K2 SE al paquet')

def profile(base,kind,name,seen=()):
    if name in seen: raise RuntimeError('Herència circular')
    p=base/kind/(name+'.json')
    if not p.exists():
        p=next((x for x in base.parent.rglob(name+'.json') if x.parent.name==kind),None)
    if p is None or not p.exists(): raise RuntimeError('Perfil base absent: '+name)
    o=json.loads(p.read_text())
    parent=o.get('inherits')
    d=profile(base,kind,parent,seen+(name,)) if parent else {}
    d.update(o)
    d.pop('inherits',None)
    return d

def check_stl(b):
    if len(b)<84 or len(b)>MAX: raise ValueError('STL buit o massa gran')
    n=struct.unpack_from('<I',b,80)[0]
    if n<4 or n>MAX_TRIANGLES or len(b)!=84+50*n: raise ValueError('STL binari no vàlid')
    lo=[float('inf')]*3; hi=[-float('inf')]*3
    for i in range(n):
        for p in range(3):
            vals=struct.unpack_from('<fff',b,84+50*i+12+12*p)
            for k,v in enumerate(vals):
                if not math.isfinite(v): raise ValueError('Coordenades no vàlides')
                lo[k]=min(lo[k],v);hi[k]=max(hi[k],v)
    d=[hi[k]-lo[k] for k in range(3)]
    if any(v<=0 or v>lim for v,lim in zip(d,[220,215,245])): raise ValueError('Peça fora del volum K2 SE')
    return d

def get_gcode(out):
    candidates=list(out.rglob('*.gcode'))
    if len(candidates)==1: b=candidates[0].read_bytes()
    elif not candidates:
        files=list(out.rglob('*.3mf'))
        if len(files)!=1: raise RuntimeError('No s’ha generat una única placa')
        with zipfile.ZipFile(files[0]) as z:
            names=[x for x in z.namelist() if x.lower().endswith('.gcode')]
            if len(names)!=1 or z.getinfo(names[0]).file_size>100_000_000: raise RuntimeError('Sortida laminada no vàlida')
            b=z.read(names[0])
    else: raise RuntimeError('Múltiples fitxers de sortida')
    if len(b)>100_000_000 or len(b)<1000 or b'\x00' in b or not re.search(rb'(?m)^\s*G[01]\s+[^;\r\n]*\bE-?\d',b) or not re.search(rb'(?m)^\s*START_PRINT\b',b) or not re.search(rb'(?m)^\s*END_PRINT\b',b): raise RuntimeError('G-code incomplet o incompatible amb les macros oficials')
    return b

def slice_file(data,material,support):
    check_stl(data)
    with tempfile.TemporaryDirectory(prefix='k2se-job-') as t:
        p=pathlib.Path(t);out=p/'out';out.mkdir()
        (p/'part.stl').write_bytes(data)
        machine=dict(OFFICIAL['machine'])
        process=dict(OFFICIAL['process'])
        solid=material.endswith('_SOLID')
        filament=dict(OFFICIAL[material.removesuffix('_SOLID')])
        if solid:
            process.update(sparse_infill_density='100%',sparse_infill_pattern='rectilinear',wall_loops='5',top_shell_layers='6',bottom_shell_layers='6',top_shell_thickness='1.2',bottom_shell_thickness='1.2',only_one_wall_top='0',outer_wall_speed='50',inner_wall_speed='75',sparse_infill_speed='80',internal_solid_infill_speed='70',top_surface_speed='45')
        if machine.get('printer_model')!='Creality K2 SE' or str(machine.get('printable_height'))!='245': raise RuntimeError('Perfil inesperat')
        process['enable_support']='1' if support else '0'
        for name,obj in [('machine',machine),('process',process),('filament',filament)]:
            (p/(name+'.json')).write_text(json.dumps(obj))
        settings=str(p/'machine.json')+';'+str(p/'process.json')
        args=['xvfb-run','-a',str(ROOT/'AppRun'),'--cli','--slice','0','--outputdir',str(out),'--load-settings',settings,'--load-filaments',str(p/'filament.json'),'--need-gcode-file',str(p/'part.stl')]
        # No wall-clock deadline: complex plates may take arbitrarily long.
        r=subprocess.run(args,cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=None)
        if r.returncode: print('Slicer exit',r.returncode,r.stdout[-1800:].decode(errors='replace'),flush=True);raise RuntimeError('El laminador ha rebutjat la peça')
        return get_gcode(out)

def cube():
    v=[(x,y,z) for z in [0,10] for x,y in [(-5,-5),(5,-5),(5,5),(-5,5)]]
    f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return bytes(80)+struct.pack('<I',len(f))+b''.join(struct.pack('<12fH',0,0,0,*v[a],*v[b],*v[c],0) for a,b,c in f)

def selftest():
    try:
        for m in MATERIALS:
            try: 
                b=slice_file(cube(),m,False)
                STATUS['materials'].append(m)
                print('Selftest',m,len(b),flush=True)
            except Exception as e: print('Selftest failed',m,str(e),flush=True);__import__('traceback').print_exc()
        STATUS['ready']=bool(STATUS['materials'])
        STATUS['state']='Prova de laminació superada' if STATUS['ready'] else 'Prova del laminador no superada; exportació directa desactivada'
    except Exception as e:
        print(str(e),flush=True);STATUS['state']='Error de configuració del laminador'

def prune_jobs():
    now=time.time()
    for token,j in list(JOBS.items()):
        if j['state'] in ('ready','error') and now-j['updated']>JOB_TTL:
            JOBS.pop(token,None)
            if JOB_KEYS.get(j['key'])==token: JOB_KEYS.pop(j['key'],None)

def slice_job(token,data,material,support):
    with LOCK:
        with JOB_LOCK:
            JOBS[token]['state']='running'
        try:
            b=slice_file(data,material,support)
            with JOB_LOCK:
                prune_jobs()
                total=sum(len(j.get('bytes',b'')) for j in JOBS.values())
                if len(b)>JOB_BUDGET or total+len(b)>JOB_BUDGET:
                    for k,j in sorted(list(JOBS.items()),key=lambda x:x[1]['updated']):
                        if j['state']!='ready': continue
                        total-=len(j['bytes'])
                        JOBS.pop(k,None)
                        if JOB_KEYS.get(j['key'])==k: JOB_KEYS.pop(j['key'],None)
                        if total+len(b)<=JOB_BUDGET: break
                if total+len(b)>JOB_BUDGET: raise RuntimeError('Fitxer massa gran per conservar-lo temporalment')
                JOBS[token].update(state='ready',bytes=b,updated=time.time(),sha256=hashlib.sha256(b).hexdigest())
            print('Slice job ready',len(b),flush=True)
        except Exception as e:
            with JOB_LOCK:
                JOBS[token].update(state='error',error=str(e),updated=time.time())
            print('Slice job failed',str(e),flush=True)

def prune_uploads():
    now=time.time()
    for token,u in list(UPLOADS.items()):
        if now-u['updated']>UPLOAD_TTL: UPLOADS.pop(token,None)

def enqueue(data,m,support):
    key=hashlib.sha256(data+m.encode()+bytes([support])).hexdigest()
    with JOB_LOCK:
        prune_jobs()
        old=JOB_KEYS.get(key)
        if old and JOBS[old]['state']!='error': return 202,{'job':old}
        now=time.time()
        last_jobs[:]=[x for x in last_jobs if now-x<3600]
        if sum(j['state'] in ('queued','running') for j in JOBS.values())>=2:
            return 429,{'error':'Laminador ocupat. Torna a provar quan acabi.'}
        if len(last_jobs)>=8: return 429,{'error':'Límit temporal de laminacions'}
        token=secrets.token_hex(32)
        JOBS[token]={'key':key,'state':'queued','updated':now}
        JOB_KEYS[key]=token
        last_jobs.append(now)
        threading.Thread(target=slice_job,args=(token,data,m,support),daemon=True).start()
        return 202,{'job':token}

class Handler(http.server.BaseHTTPRequestHandler):
    def headers_common(self):
        self.send_header('Access-Control-Allow-Origin',ORIGIN)
        self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Cache-Control','no-store')
    def send_json(self,code,body):
        b=json.dumps(body).encode()
        self.send_response(code);self.headers_common();self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204);self.headers_common();self.end_headers()
    def do_GET(self):
        if self.path=='/health': return self.send_json(200,{**STATUS,'jobs':True,'jobTtlSeconds':JOB_TTL,'sliceTimeoutSeconds':SLICE_TIMEOUT,'maxTriangles':MAX_TRIANGLES,'maxStlBytes':MAX,'chunkUpload':True,'chunkSize':CHUNK_SIZE})
        match=re.fullmatch(r'/jobs/([a-f0-9]{64})(/file|/zip)?',urlparse(self.path).path)
        if not match: return self.send_json(404,{'error':'No disponible'})
        with JOB_LOCK:
            prune_jobs()
            j=JOBS.get(match[1])
            if not j: return self.send_json(404,{'error':'Treball caducat o desconegut'})
            state=j['state']
            info={k:j[k] for k in ('state','error','sha256') if k in j}
            b=j.get('bytes')
            if b is not None: info['size']=len(b)
        if not match[2]: return self.send_json(200,info)
        if state!='ready': return self.send_json(409,info)
        content_type='application/octet-stream'; filename='peca-k2-se.gcode'
        if match[2]=='/zip':
            import io
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z: z.writestr(filename,b)
            b=buf.getvalue();content_type='application/zip';filename='peca-k2-se.zip'
        try:
            self.send_response(200);self.headers_common();self.send_header('Content-Type',content_type);self.send_header('Content-Disposition','attachment; filename="'+filename+'"');self.send_header('Content-Length',str(len(b)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(b)
        except (BrokenPipeError,ConnectionResetError): pass
    def upload_post(self,match):
        from urllib.parse import parse_qs
        token,action=match.groups()
        q=parse_qs(urlparse(self.path).query)
        try:
            if action=='init':
                size=int(q.get('size',['0'])[0]); sha=q.get('sha',[''])[0]; m=q.get('material',[''])[0]; support=q.get('support',['0'])[0]=='1'
                if not 84<=size<=MAX or not re.fullmatch(r'[a-f0-9]{64}',sha) or m not in STATUS['materials']: raise ValueError('Metadades STL no vàlides')
                key=(size,sha,m,support)
                with UPLOAD_LOCK:
                    prune_uploads()
                    u=UPLOADS.get(token)
                    if u and u['key']!=key: raise ValueError('Identificador de transferència no vàlid')
                    if not u:
                        if sum(not x['job'] for x in UPLOADS.values())>=2: return self.send_json(429,{'error':'Transferències ocupades'})
                        if len(UPLOADS)>=32:
                            done=sorted((k for k,x in UPLOADS.items() if x['job']),key=lambda k:UPLOADS[k]['updated'])
                            if done:UPLOADS.pop(done[0],None)
                        u={'key':key,'parts':{},'updated':time.time(),'job':None};UPLOADS[token]=u
                    u['updated']=time.time()
                    return self.send_json(200,{'received':list(u['parts']),'job':u['job']})
            if action=='commit':
                with UPLOAD_LOCK:
                    prune_uploads();u=UPLOADS.get(token)
                    if not u:return self.send_json(404,{'error':'Transferència caducada'})
                    if u['job']:return self.send_json(202,{'job':u['job']})
                    size,sha,m,support=u['key'];count=(size+CHUNK_SIZE-1)//CHUNK_SIZE
                    if len(u['parts'])!=count:return self.send_json(409,{'error':'Falten blocs STL'})
                    data=b''.join(u['parts'][i] for i in range(count));u['updated']=time.time()
                if len(data)!=size or hashlib.sha256(data).hexdigest()!=sha: raise ValueError('Integritat STL incorrecta')
                check_stl(data)
                code,result=enqueue(data,m,support)
                if code==202:
                    with UPLOAD_LOCK:
                        if UPLOADS.get(token) is u:u['job']=result['job'];u['parts'].clear();u['updated']=time.time()
                return self.send_json(code,result)
            idx=int(action)
            with UPLOAD_LOCK:
                prune_uploads();u=UPLOADS.get(token)
                if not u:return self.send_json(404,{'error':'Transferència caducada'})
                if u['job']:return self.send_json(200,{'ok':True})
                size=u['key'][0];expected=min(CHUNK_SIZE,size-idx*CHUNK_SIZE)
            n=int(self.headers.get('Content-Length','0'))
            if idx<0 or expected<=0 or n!=expected: raise ValueError('Mida del bloc incorrecta')
            self.connection.settimeout(120)
            data=self.rfile.read(n)
            if len(data)!=n: raise ValueError('Bloc incomplet')
            with UPLOAD_LOCK:
                if UPLOADS.get(token) is not u:return self.send_json(404,{'error':'Transferència caducada'})
                if not u['job']:u['parts'][idx]=data
                u['updated']=time.time()
            return self.send_json(200,{'ok':True})
        except (ValueError,TimeoutError) as e:
            return self.send_json(400,{'error':str(e)})
        except (BrokenPipeError,ConnectionResetError): return

    def do_POST(self):
        match=re.fullmatch(r'/uploads/([a-f0-9]{64})/(init|commit|[0-9]{1,3})',urlparse(self.path).path)
        if match:
            if self.headers.get('Origin')!=ORIGIN:return self.send_json(403,{'error':'Origen no permès'})
            if not STATUS['ready']:return self.send_json(503,{'error':STATUS['state']})
            return self.upload_post(match)
        if urlparse(self.path).path not in ('/slice','/jobs'): return self.send_json(404,{'error':'No disponible'})
        if self.headers.get('Origin')!=ORIGIN: return self.send_json(403,{'error':'Origen no permès'})
        if not STATUS['ready']: return self.send_json(503,{'error':STATUS['state']})
        from urllib.parse import parse_qs
        q=parse_qs(urlparse(self.path).query);m=q.get('material',[''])[0];support=q.get('support',['0'])[0]=='1'
        if m not in STATUS['materials']: return self.send_json(400,{'error':'Material no disponible'})
        try: n=int(self.headers.get('Content-Length','0'))
        except ValueError: n=0
        if n<84 or n>MAX: return self.send_json(413,{'error':'Mida STL no admesa'})
        if urlparse(self.path).path=='/jobs':
            try:
                self.connection.settimeout(120)
                data=self.rfile.read(n)
                if len(data)!=n: raise ValueError('Transferència STL incompleta')
                check_stl(data)
                code,result=enqueue(data,m,support)
                return self.send_json(code,result)
            except ValueError as e: return self.send_json(400,{'error':str(e)})
            except (BrokenPipeError,ConnectionResetError): return
        if not LOCK.acquire(False): return self.send_json(429,{'error':'Laminador ocupat'})
        try:
            now=time.time();last_jobs[:]=[x for x in last_jobs if now-x<3600]
            if len(last_jobs)>=8: return self.send_json(429,{'error':'Límit temporal de laminacions'})
            self.connection.settimeout(20);data=self.rfile.read(n);last_jobs.append(now)
            b=slice_file(data,m,support)
            self.send_response(200);self.headers_common();self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Disposition','attachment; filename="peca-k2-se.gcode"');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        except ValueError as e: self.send_json(400,{'error':str(e)})
        except Exception as e:
            print('Slice failed',str(e),flush=True);__import__('traceback').print_exc()
            try: self.send_json(422,{'error':'No s’ha pogut laminar amb el perfil oficial. No s’ha generat cap fitxer.'})
            except Exception: pass
        finally: LOCK.release()

if __name__=='__main__':
    threading.Thread(target=selftest,daemon=True).start()
    http.server.ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','10000'))),Handler).serve_forever()
