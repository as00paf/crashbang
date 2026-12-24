// The race camera's feel (CB-9), on the Camera of every race scene. It goes by whoever the camera follows, so it is the
// same for a rider, a duo's gunner and a player who watches after going out.
// - Speed: the view opens up, from `near` m behind the GT at `slowSpeed` m/s or less to `far` m at `fastSpeed` or more. (A
//   script cannot change the camera's field of view, so the distance does it.)
// - Shakes: landings (harder from higher), snowballs, kicks, leaping onto a GT, falling off.
// Events in: gt.landed (Map racer/impact/air), snowball.hit, gt.kicked (Map target), gt.stolen (Map thief), gt.knocked_off.
// @param near: Float = 6.5
// @param far: Float = 11.0
// @param slowSpeed: Float = 8.0
// @param fastSpeed: Float = 27.0
// @param sharpness: Float = 2.5

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun camera(ctx: ScriptContext) = ctx.entity.getComponent(ScriptFollowCamera::class)

var last: Vector3f? = null
var followed = ""
var speed = 0f

fun shake(ctx: ScriptContext, who: Any?, amount: Float) {
    val cam = camera(ctx) ?: return
    if (cam.target?.name == who) cam.shake(amount)
}

onCreate { ctx ->
    fun of(m: Any?, key: String) = (m as? Map<*, *>)?.get(key)
    ctx.events.on("gt.landed") { m ->
        val impact = (of(m, "impact") as? Number)?.toFloat() ?: 0f
        if (impact > 2f) shake(ctx, of(m, "racer"), (impact / 16f).coerceIn(0.15f, 0.6f))
    }
    ctx.events.on("snowball.hit") { m -> shake(ctx, of(m, "target"), 0.35f) }
    ctx.events.on("gt.kicked") { m -> shake(ctx, of(m, "target"), 0.4f) }
    ctx.events.on("gt.stolen") { m -> shake(ctx, of(m, "thief"), 0.3f) }
    ctx.events.on("gt.knocked_off") { n -> shake(ctx, n, 0.7f) }
    camera(ctx)?.distance = prop(ctx, "near", 6.5f)
}

onUpdate { ctx, dt ->
    val cam = camera(ctx) ?: return@onUpdate
    val target = cam.target ?: return@onUpdate
    val p = Vector3f(target.transform.position)
    val old = last
    last = p
    if (old == null || dt <= 0f || target.name != followed) { followed = target.name; return@onUpdate }
    val now = p.distance(old) / dt                  // from its place: another player's GT reports no speed here
    if (now < 60f) speed += (now - speed) * minOf(6f * dt, 1f)          // else it was put back at a gate
    val near = prop(ctx, "near", 6.5f)
    val slow = prop(ctx, "slowSpeed", 8f)
    val k = ((speed - slow) / (prop(ctx, "fastSpeed", 27f) - slow)).coerceIn(0f, 1f)
    val want = near + (prop(ctx, "far", 11f) - near) * k
    cam.distance = cam.distance + (want - cam.distance) * minOf(prop(ctx, "sharpness", 2.5f) * dt, 1f)
}
