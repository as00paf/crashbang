// The race camera's feel (CB-9, CB-20), on the Camera of every race scene. It goes by whoever the camera follows, so it is
// the same for a rider, a duo's gunner and a player who watches after going out.
// - Speed: the view widens by `widen` degrees at `fastSpeed` m/s; the camera stays `near` m behind and falls back `trail` m
//   at most. The engine eases it (speedFov, maxTrail) and turns the view into corners (lookAhead).
// - Look back: while cb.look_back is held the camera stands before the GT and looks up the run, at once. Two riders on one
//   screen share the view, so either gamepad turns it. Online each player turns their own.
// - Shakes: landings (harder from higher), snowballs, kicks, leaping onto a GT, falling off.
// - On foot (CB-10): while the racer it follows is off their GT it follows the rider, through a marker named Feet that always
//   faces down the run, so the view does not swing round. `followed` is the racer, whichever of the two it looks at.
// Events in: course.line, gt.on_foot, gt.seated, gt.landed (Map racer/impact/air), snowball.hit, gt.kicked (Map target), gt.stolen (Map thief), gt.knocked_off,
//   camera.look_back (Boolean: as if held; for the online tests, whose timeline presses on the host only).
// @param near: Float = 6.5
// @param trail: Float = 1.5
// @param widen: Float = 18.0
// @param fastSpeed: Float = 32.0
// @param lookAhead: Float = 0.4
// @param lookAheadMax: Float = 8.0

fun prop(ctx: ScriptContext, name: String) = ctx.properties[name]!!.toFloat()
fun camera(ctx: ScriptContext) = ctx.entity.getComponent(ScriptFollowCamera::class)

var followed = ""
val feet = HashMap<String, Vector3f>()
var marker: ScriptEntity? = null
var told = false

// The course line (Course.kts, CB-19): how far down the run a place is, how far right of its middle, and the way down there (x, z).
// Without one the run goes straight down -Z.
var bends = false
var way: (Vector3f) -> FloatArray = { floatArrayOf(-it.z, it.x, 0f, -1f) }
@Suppress("UNCHECKED_CAST")
fun watchLine(ctx: ScriptContext) {
    ctx.events.on("course.line") { m ->
        val map = m as? Map<*, *> ?: return@on
        bends = true
        way = map["at"] as (Vector3f) -> FloatArray
    }
    ctx.events.emit("course.ask", null)
}

fun looksBack(ctx: ScriptContext): Boolean {
    val duo = !ctx.net.isOnline &&
        (ctx.saves.data["mode"] == "doubles" || (ctx.saves.data["mode"] == "standing" && ctx.saves.data["duo"] == true))
    if (told) return true
    return if (duo) (0..1).any { ctx.input.player(it).isActionDown("cb.look_back") } else ctx.input.isActionDown("cb.look_back")
}

fun shake(ctx: ScriptContext, who: Any?, amount: Float) {
    val cam = camera(ctx) ?: return
    if (cam.target != null && followed == who) cam.shake(amount)
}

onCreate { ctx ->
    watchLine(ctx)
    fun of(m: Any?, key: String) = (m as? Map<*, *>)?.get(key)
    ctx.events.on("gt.landed") { m ->
        val impact = (of(m, "impact") as? Number)?.toFloat() ?: 0f
        if (impact > 2f) shake(ctx, of(m, "racer"), (impact / 16f).coerceIn(0.15f, 0.6f))
    }
    ctx.events.on("snowball.hit") { m -> shake(ctx, of(m, "target"), 0.35f) }
    ctx.events.on("gt.kicked") { m -> shake(ctx, of(m, "target"), 0.4f) }
    ctx.events.on("gt.stolen") { m -> shake(ctx, of(m, "thief"), 0.3f) }
    ctx.events.on("gt.knocked_off") { n -> shake(ctx, n, 0.7f) }
    ctx.events.on("gt.on_foot") { m ->
        val p = (of(m, "at") as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size >= 3) feet.getOrPut(of(m, "racer").toString()) { Vector3f() }.set(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> feet.remove(of(m, "racer").toString()) }
    ctx.events.on("camera.look_back") { on -> told = on == true }
    followed = camera(ctx)?.target?.name ?: ""
    camera(ctx)?.let {
        it.distance = prop(ctx, "near")
        it.maxTrail = prop(ctx, "trail")
        it.speedFov = prop(ctx, "widen")
        it.speedFovAt = prop(ctx, "fastSpeed")
        it.lookAhead = prop(ctx, "lookAhead")
        it.lookAheadMax = prop(ctx, "lookAheadMax")
    }
}

onUpdate { ctx, dt ->
    val cam = camera(ctx) ?: return@onUpdate
    val target = cam.target ?: return@onUpdate
    val racer = if (target.name == "Feet") followed else target.name
    val foot = feet[racer]
    if (foot != null) {
        val m = marker ?: ctx.scene.spawnPrimitive("sphere", foot, null, "none")?.also {
            it.name = "Feet"
            it.visible = false
            marker = it
        } ?: return@onUpdate
        val to = Vector3f(foot.x, foot.y + 0.4f, foot.z)
        val w = way(foot)
        m.transform.rotation.set(0f, Math.toDegrees(kotlin.math.atan2(w[2], w[3]).toDouble()).toFloat(), 0f)
        if (target.name != "Feet") { m.transform.position.set(to); cam.target = m }
        else m.transform.position.lerp(to, minOf(18f * dt, 1f))
    } else if (target.name == "Feet") cam.target = ctx.scene.find(racer)
    followed = racer
    cam.yawOffset = if (looksBack(ctx)) 180f else 0f
}
