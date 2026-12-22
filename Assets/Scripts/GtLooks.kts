// The player GT's looks (cosmetic only): paint, runner colour, jacket colour and body shape, from
// ctx.saves.data["looks"] (a map of option indexes: paint, trim, jacket, shape). Put it on a child of the GT (Looks):
// it styles its parent's parts (Body, Nose, Helmet, RunnerL/R, Rider and the Rocket_/Shark_/Retro_ shape parts) and
// shows the gunner (Gunner, GunnerHelmet) in doubles. It also publishes the catalogue the Garage shows, in
// ctx.saves.data["looks.catalog"] (colors, shapes, shapeStars: the stars a shape needs).
// Online (CB-6), on a GT of the pool (Net_1..n): the looks its pilot sent ("looks" in their player data), or, for a
// player who never opened the Garage, a paint of the GT's own so the pack can be told apart.
// Events in: net.playerChanged, net.playerLeft, looks.changed (re-apply after the Garage changed ctx.saves.data["looks"]).

val colorNames = listOf("Yellow", "Blue", "Red", "Green", "White", "Black", "Grey")
val colors = listOf(
    Vector4f(1f, 0.78f, 0.17f, 1f), Vector4f(0.18f, 0.44f, 0.85f, 1f), Vector4f(0.86f, 0.2f, 0.18f, 1f),
    Vector4f(0.2f, 0.7f, 0.3f, 1f), Vector4f(0.95f, 0.96f, 0.98f, 1f), Vector4f(0.08f, 0.09f, 0.11f, 1f),
    Vector4f(0.55f, 0.59f, 0.63f, 1f))
val shapeNames = listOf("Classic", "Rocket", "Shark", "Retro")
val shapeStars = listOf(0, 2, 4, 6)
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0)
val paintParts = listOf("Body", "Nose", "Helmet", "GunnerHelmet", "Rocket_Cone", "Rocket_FinL", "Rocket_FinR",
    "Shark_Fin", "Retro_TailL", "Retro_TailR")
val shapePrefixes = listOf("", "Rocket_", "Shark_", "Retro_")

// A part of this GT: an entity with that name whose parent is the GT (other GTs have parts of the same names).
fun part(ctx: ScriptContext, gt: ScriptEntity, name: String): ScriptEntity? =
    ctx.scene.findAll(name).firstOrNull { it.parent?.id == gt.id }

fun paint(ctx: ScriptContext, gt: ScriptEntity, name: String, c: Vector4f) {
    part(ctx, gt, name)?.getComponent(ScriptMaterial::class)?.color = c
}

fun option(looks: Map<*, *>?, key: String, size: Int): Int {
    val i = (looks?.get(key) as? Number)?.toInt() ?: defaults.getValue(key)
    return if (i in 0 until size) i else defaults.getValue(key)
}

// The crew of an online GT (player ids), or null for the offline player's.
fun crew(ctx: ScriptContext, gt: ScriptEntity): List<Int>? {
    val i = gt.name.removePrefix("Net_").toIntOrNull()?.takeIf { gt.name.startsWith("Net_") } ?: return null
    val crews = (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>
    return (crews?.getOrNull(i - 1) as? List<*>)?.map { (it as Number).toInt() } ?: listOf()
}

fun looksOf(ctx: ScriptContext, gt: ScriptEntity): Map<*, *>? {
    val crew = crew(ctx, gt) ?: return ctx.saves.data["looks"] as? Map<*, *>
    val sent = crew.firstOrNull()?.let { ctx.net.player(it) }?.data?.get("looks") as? Map<*, *>
    return sent ?: mapOf("paint" to (gt.name.removePrefix("Net_").toInt() - 1) % colors.size)
}

fun apply(ctx: ScriptContext) {
    val gt = ctx.entity.parent ?: return
    val looks = looksOf(ctx, gt)
    val paintColor = colors[option(looks, "paint", colors.size)]
    for (p in paintParts) paint(ctx, gt, p, paintColor)
    val trim = colors[option(looks, "trim", colors.size)]
    paint(ctx, gt, "RunnerL", trim)
    paint(ctx, gt, "RunnerR", trim)
    val jacket = colors[option(looks, "jacket", colors.size)]
    paint(ctx, gt, "Rider", jacket)
    paint(ctx, gt, "Gunner", jacket)
    val shape = option(looks, "shape", shapeNames.size)
    part(ctx, gt, "Nose")?.active = shape != 1
    for (prefix in shapePrefixes.drop(1)) {
        val on = prefix == shapePrefixes[shape]
        for (n in listOf("Cone", "FinL", "FinR", "Fin", "Jaw", "TailL", "TailR", "Bumper")) {
            part(ctx, gt, prefix + n)?.active = on
        }
    }
    val mode = ctx.saves.data["mode"]
    val duo = mode == "doubles" || (mode == "standing" && ctx.saves.data["duo"] == true && gt.name == "Player")
    val doubles = (crew(ctx, gt)?.count { ctx.net.player(it) != null } ?: if (duo) 2 else 1) > 1
    part(ctx, gt, "Gunner")?.active = doubles
    part(ctx, gt, "GunnerHelmet")?.active = doubles
}

onCreate { ctx ->
    ctx.saves.data["looks.catalog"] = hashMapOf<String, Any?>(
        "colors" to colorNames, "shapes" to shapeNames, "shapeStars" to shapeStars)
    apply(ctx)
    val gt = ctx.entity.parent
    val looks = gt?.let { looksOf(ctx, it) }
    ctx.log.info("GtLooks: ${gt?.name} paint ${colorNames[option(looks, "paint", colors.size)]}, " +
        "shape ${shapeNames[option(looks, "shape", shapeNames.size)]}")
    ctx.events.on("looks.changed") { _ -> apply(ctx) }
    if (gt != null && gt.name.startsWith("Net_")) for (e in listOf("net.playerChanged", "net.playerLeft")) ctx.events.on(e) { _ -> apply(ctx) }
}
