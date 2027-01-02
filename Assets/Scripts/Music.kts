// The music of a scene (CB-17), on the entity `Music`; each child is a take of the scene's song with its own Audio Source (Tools/music_scenes.py).
// Two takes play in turn, one a visit; a song that is still there (Restart race, Race again) goes on instead. Fades in at the start and out at `music.leave`.
// The engine does the rest: the player's Music volume (ctx.game.musicVolume, Title.kts), the quieter music while the game is paused, and a song goes on while the next
// scene loads, then fades out unless it is taken over (Keep across scenes). Online nothing pauses, so there this script lowers it while the pause menu is open.
// Events in: music.leave (seconds).
// @param song: String = menu
// @param volume: Float = 0.8
// @param fadeIn: Float = 1.0
// @param duck: Float = 0.5

var source: ScriptAudioSource? = null
var leaving = false
var low = false

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

onCreate { ctx ->
    val song = ctx.properties["song"] ?: "menu"
    val takes = ctx.entity.children.filter { it.getComponent(ScriptAudioSource::class) != null }.sortedBy { it.name }
    if (takes.isNotEmpty()) {
        val volume = prop(ctx, "volume", 0.8f)
        val there = takes.firstOrNull { it.getComponent(ScriptAudioSource::class)!!.position > 0f }
        val turn = (ctx.saves.data["music.turn.$song"] as? Number)?.toInt() ?: 0
        if (there == null && takes.size > 1) ctx.saves.data["music.turn.$song"] = (turn + 1) % takes.size
        val take = there ?: takes[turn % takes.size]
        source = take.getComponent(ScriptAudioSource::class)?.also {
            it.volume = if (there != null) volume else 0f
            if (there == null) it.fadeTo(volume, prop(ctx, "fadeIn", 1f))
            it.play()
        }
        ctx.log.info("Music: ${take.name}${if (there != null) " goes on" else ""}")
    }
    ctx.events.on("music.leave") { s ->
        leaving = true
        source?.fadeTo(0f, (s as? Number)?.toFloat() ?: 0.4f)
    }
}

onUpdate { ctx, _ ->
    if (leaving || ctx.properties["song"] == "menu") return@onUpdate
    val open = ctx.net.isOnline && ctx.scene.find("PauseMenu")?.getComponent(ScriptUiElement::class)?.visible == true
    if (open != low) { low = open; source?.fadeTo(prop(ctx, "volume", 0.8f) * if (open) prop(ctx, "duck", 0.5f) else 1f, 0.3f) }
}
