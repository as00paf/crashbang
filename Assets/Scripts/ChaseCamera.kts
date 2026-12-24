// The race camera's feel (CB-9), on the Camera of every race scene. It goes by whoever the camera follows, so it is the
// same for a rider, a duo's gunner and a player who watches after going out.
// - Speed: the view opens up, from `near` m behind the GT at `slowSpeed` m/s or less to `far` m at `fastSpeed` or more. (A
//   script cannot change the camera's field of view, so the distance does it.)
// - Shakes: landings (harder from higher), snowballs, kicks, leaping onto a GT, falling off.
// - On foot (CB-10): while the racer it follows is off their GT it follows the rider, through a marker named Feet that always
//   faces down the run, so the view does not swing round. `followed` is the racer, whichever of the two it looks at.
// Events in: gt.on_foot, gt.seated, gt.landed (Map racer/impact/air), snowball.hit, gt.kicked (Map target), gt.stolen (Map thief), gt.knocked_off.
// @param near: Float = 6.5
// @param far: Float = 11.0
// @param slowSpeed: Float = 8.0
// @param fastSpeed: Float = 27.0
// @param sharpness: Float = 2.5

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun camera(ctx: ScriptContext) = ctx.entity.getComponent(ScriptFollowCamera::class)

var last: Vector3f? = null
var followed = ""
var walked = false
val feet = HashMap<String, Vector3f>()
var marker: ScriptEntity? = null
var speed = 0f

fun shake(ctx: ScriptContext, who: Any?, amount: Float) {
    val cam = camera(ctx) ?: return
    if (cam.target != null && followed == who) cam.shake(amount)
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
    ctx.events.on("gt.on_foot") { m ->
        val p = (of(m, "at") as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size >= 3) feet.getOrPut(of(m, "racer").toString()) { Vector3f() }.set(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> feet.remove(of(m, "racer").toString()) }
    followed = camera(ctx)?.target?.name ?: ""
    camera(ctx)?.distance = prop(ctx, "near", 6.5f)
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
        if (target.name != "Feet") { m.transform.position.set(to); m.transform.rotation.set(0f, 180f, 0f); cam.target = m }
        else m.transform.position.lerp(to, minOf(18f * dt, 1f))
    } else if (target.name == "Feet") cam.target = ctx.scene.find(racer)
    val p = Vector3f(foot ?: ctx.scene.find(racer)?.transform?.position ?: return@onUpdate)
    val old = last
    last = p
    if (old == null || dt <= 0f || racer != followed || walked != (foot != null)) { followed = racer; walked = foot != null; return@onUpdate }
    val now = p.distance(old) / dt                  // from its place: another player's GT reports no speed here
    if (now < 60f) speed += (now - speed) * minOf(6f * dt, 1f)          // else it was put back at a gate
    val near = prop(ctx, "near", 6.5f)
    val slow = prop(ctx, "slowSpeed", 8f)
    val k = ((speed - slow) / (prop(ctx, "fastSpeed", 27f) - slow)).coerceIn(0f, 1f)
    val want = near + (prop(ctx, "far", 11f) - near) * k
    cam.distance = cam.distance + (want - cam.distance) * minOf(prop(ctx, "sharpness", 2.5f) * dt, 1f)
}
