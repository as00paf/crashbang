// The music of a scene (CB-17), on the entity `Music`; each child is a take of the scene's song with its own Audio Source (Tools/music_scenes.py).
// Two takes play in turn, one a visit. Fades in at the start, out at `music.leave`, and sinks to `duck` while the pause menu is open: heard online only, where nothing
// freezes. A paused game stops every sound, and a script cannot start one until it goes on (reported); the song then goes on where it was, rising from `duck`.
// The player's Music volume (ctx.saves.data["volume.music"], 0 to 1, Title.kts) counts on top: the engine gives a script no say over its Music bus.
// Events in: music.leave (seconds), game.pause_requested.
// @param song: String = menu
// @param volume: Float = 0.8
// @param fadeIn: Float = 1.0
// @param duck: Float = 0.3

var source: ScriptAudioSource? = null
var level = 0f              // the fades: 0 to 1
var speed = 1f              // of `level`, a second
var leaving = false
var menu = false

fun number(ctx: ScriptContext, key: String, def: Float) = (ctx.saves.data[key] as? Number)?.toFloat() ?: def
fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

fun apply(ctx: ScriptContext) {
    source?.volume = level * prop(ctx, "volume", 0.8f) * number(ctx, "volume.music", 1f)
}

// The pause menu of a race. On the title the same menu is the Options page, where the player wants to hear the volume.
fun pauseOpen(ctx: ScriptContext) = !menu && ctx.scene.find("PauseMenu")?.getComponent(ScriptUiElement::class)?.visible == true

onCreate { ctx ->
    val song = ctx.properties["song"] ?: "menu"
    menu = song == "menu"
    val takes = ctx.entity.children.filter { it.getComponent(ScriptAudioSource::class) != null }.sortedBy { it.name }
    if (takes.isNotEmpty()) {
        val turn = number(ctx, "music.turn.$song", 0f).toInt()
        if (takes.size > 1) ctx.saves.data["music.turn.$song"] = (turn + 1) % takes.size
        val take = takes[turn % takes.size]
        source = take.getComponent(ScriptAudioSource::class)
        speed = 1f / maxOf(prop(ctx, "fadeIn", 1f), 0.01f)
        apply(ctx)
        source?.play()
        ctx.log.info("Music: ${take.name}")
    }
    ctx.events.on("music.leave") { s ->
        leaving = true
        speed = 1f / maxOf((s as? Number)?.toFloat() ?: 0.4f, 0.01f)
    }
    // A paused game runs no onUpdate: sink now, and rise in onUpdate when it goes on.
    ctx.events.on("game.pause_requested") { _ ->
        if (!menu && !leaving) { level = minOf(level, prop(ctx, "duck", 0.3f)); speed = 3f; apply(ctx) }
    }
}

onUpdate { ctx, dt ->
    val target = if (leaving) 0f else if (pauseOpen(ctx)) prop(ctx, "duck", 0.3f) else 1f
    if (level < target) level = minOf(target, level + speed * dt) else if (level > target) level = maxOf(target, level - speed * dt)
    apply(ctx)
}
