extends Node
## Global signal bus. Emitters: gameplay. Listeners: UI, audio, VFX, cutscenes, world.
@warning_ignore_start("unused_signal")
signal player_spawned(player: Node3D)
signal player_stats_changed            ## hp / stamina / focus / flasks / ash
signal player_damaged(amount: float)
signal player_died
signal player_respawned
signal weapon_changed(id: StringName)
signal weapon_acquired(id: StringName)
signal item_acquired(title: String, subtitle: String, icon: StringName)
signal ash_changed(total: int, delta: int)
signal ash_dropped(pos: Vector3)
signal lock_on_changed(target: Node3D)         ## null when released
signal enemy_damaged(enemy: Node3D, amount: float, crit: bool)
signal enemy_died(enemy: Node3D)
signal enemy_alerted(enemy: Node3D)
signal boss_started(boss: Node3D)
signal boss_hp_changed(hp: float, max_hp: float, damage: float)
signal boss_phase_changed(phase: int)
signal boss_defeated(boss: Node3D)
signal prompt(text: String)                    ## interaction prompt, "" hides it
signal message(text: String)                   ## ground message / dialogue box, "" hides it
signal area_entered(jp: String, en: String)
signal banner(kind: StringName)                ## &"died" &"victory" &"oathflame" (lit) &"ash" (recovered)
signal oathflame_rested(flame: Node3D)
signal checkpoint_set(pos: Transform3D)
signal subtitle(speaker: String, en: String, jp: String, duration: float)   ## en=="" hides
signal letterbox(on: bool)
signal fade(alpha: float, time: float, color: Color)
signal shake(trauma: float, origin: Vector3)   ## origin == Vector3.INF -> global
signal state_changed(state: int)
signal world_reset                             ## rest / death: enemies respawn
@warning_ignore_restore("unused_signal")
