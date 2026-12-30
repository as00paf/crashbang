// The player GT's looks and the rider's (cosmetic only), from ctx.saves.data["looks"], a map of option indexes: the GT's
// paint, trim (runner colour) and shape (body), the rider's jacket, helmet (colour; 0 is the GT's paint), hat (on the
// helmet) and gear (scarf, backpack, cape: in the GT's paint). Put it on a child of the GT (Looks):
// it styles its parent's parts (Body: the seat, RunnerL/R and Ski, Helmet, Rider, Nose on the GTs that are still boxes, and the parts named <option>_<part>: Rocket_Cone, Beanie_Pom, Scarf_Ring...) and
// shows the gunner (Gunner, GunnerHelmet) in doubles. It also publishes the catalogue the Garage shows, in
// ctx.saves.data["looks.catalog"]: per option key the names, and "<key>.stars" the stars each one needs.
// Online (CB-6), on a GT of the pool (Net_1..n): the looks its pilot sent ("looks" in their player data), or, for a
// player who never opened the Garage, a paint of the GT's own so the pack can be told apart. The gunner of a duo wears their own jacket and helmet.
// Events in: net.playerChanged, net.playerLeft, looks.changed (re-apply: the Garage changed ctx.saves.data["looks"], or Title loaded them).

val colorNames = listOf("Yellow", "Blue", "Red", "Green", "White", "Black", "Grey")
val colors = listOf(
    Vector4f(1f, 0.78f, 0.17f, 1f), Vector4f(0.18f, 0.44f, 0.85f, 1f), Vector4f(0.86f, 0.2f, 0.18f, 1f),
    Vector4f(0.2f, 0.7f, 0.3f, 1f), Vector4f(0.95f, 0.96f, 0.98f, 1f), Vector4f(0.08f, 0.09f, 0.11f, 1f),
    Vector4f(0.55f, 0.59f, 0.63f, 1f))
val shapeNames = listOf("Classic", "Rocket", "Shark", "Retro")
val shapeStars = listOf(0, 2, 4, 6)
val hatNames = listOf("None", "Beanie", "Viking", "Crown")
val hatStars = listOf(0, 0, 3, 8)
val gearNames = listOf("None", "Scarf", "Pack", "Cape")
val gearStars = listOf(0, 0, 2, 5)
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0, "helmet" to 0, "hat" to 0, "gear" to 0)
val paintParts = listOf("Body", "Nose", "Rocket_Cone", "Rocket_FinL", "Rocket_FinR",
    "Shark_Fin", "Retro_TailL", "Retro_TailR")
// Every optional part, by the option that shows it.
val parts = mapOf(
    "Rocket" to listOf("Cone", "FinL", "FinR"), "Shark" to listOf("Fin", "Jaw"), "Retro" to listOf("TailL", "TailR", "Bumper"),
    "Beanie" to listOf("Brim", "Pom"), "Viking" to listOf("HornL", "HornR"), "Crown" to listOf("Band", "Gem"),
    "Scarf" to listOf("Ring", "Tail"), "Pack" to listOf("Bag", "Roll"), "Cape" to listOf("Cloth"))
val coloured = listOf("Beanie_Brim", "Scarf_Ring", "Scarf_Tail", "Pack_Bag", "Cape_Cloth")     // in the GT's paint

// A part of this GT or its rider, as they were at the start: after a steal (Brawl.kts) the GT's own parts are under
// another rider, and keep these looks there.
val own = HashMap<String, ScriptEntity>()
fun part(ctx: ScriptContext, gt: ScriptEntity, name: String): ScriptEntity? = own[name]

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
    return sent(ctx, crew, 0) ?: mapOf("paint" to (gt.name.removePrefix("Net_").toInt() - 1) % colors.size)
}

// The looks of a crew's pilot (0) or gunner (1), of those who are here.
fun sent(ctx: ScriptContext, crew: List<Int>, seat: Int) =
    crew.mapNotNull { ctx.net.player(it) }.getOrNull(seat)?.data?.get("looks") as? Map<*, *>

fun helmetColor(looks: Map<*, *>?, paint: Vector4f) =
    option(looks, "helmet", colors.size + 1).let { if (it == 0) paint else colors[it - 1] }

// Shows the parts of the chosen option, hides those of the others.
fun choose(ctx: ScriptContext, gt: ScriptEntity, names: List<String>, chosen: Int) {
    for ((i, n) in names.withIndex()) for (p in parts[n] ?: listOf()) part(ctx, gt, "${n}_$p")?.active = i == chosen
}

fun apply(ctx: ScriptContext) {
    val gt = ctx.entity.parent ?: return
    val looks = looksOf(ctx, gt)
    val paintColor = colors[option(looks, "paint", colors.size)]
    for (p in paintParts) paint(ctx, gt, p, paintColor)
    val trim = colors[option(looks, "trim", colors.size)]
    paint(ctx, gt, "RunnerL", trim)
    paint(ctx, gt, "RunnerR", trim)
    paint(ctx, gt, "Ski", trim)
    val jacket = colors[option(looks, "jacket", colors.size)]
    paint(ctx, gt, "Rider", jacket)
    paint(ctx, gt, "Helmet", helmetColor(looks, paintColor))
    for (p in coloured) paint(ctx, gt, p, paintColor)
    val gunner = crew(ctx, gt)?.let { sent(ctx, it, 1) } ?: looks
    paint(ctx, gt, "Gunner", colors[option(gunner, "jacket", colors.size)])
    paint(ctx, gt, "GunnerHelmet", helmetColor(gunner, paintColor))
    val shape = option(looks, "shape", shapeNames.size)
    part(ctx, gt, "Nose")?.active = shape != 1
    choose(ctx, gt, shapeNames, shape)
    choose(ctx, gt, hatNames, option(looks, "hat", hatNames.size))
    choose(ctx, gt, gearNames, option(looks, "gear", gearNames.size))
    val mode = ctx.saves.data["mode"]
    val duo = mode == "doubles" || (mode == "standing" && ctx.saves.data["duo"] == true && gt.name == "Player")
    val doubles = (crew(ctx, gt)?.count { ctx.net.player(it) != null } ?: if (duo) 2 else 1) > 1
    part(ctx, gt, "Gunner")?.active = doubles
    part(ctx, gt, "GunnerHelmet")?.active = doubles
}

onCreate { ctx ->
    ctx.saves.data["looks.catalog"] = hashMapOf<String, Any?>(
        "paint" to colorNames, "trim" to colorNames, "jacket" to colorNames, "helmet" to listOf("Match") + colorNames,
        "shape" to shapeNames, "shape.stars" to shapeStars, "hat" to hatNames, "hat.stars" to hatStars,
        "gear" to gearNames, "gear.stars" to gearStars)
    ctx.entity.parent?.children?.forEach { own[it.name] = it }
    apply(ctx)
    val gt = ctx.entity.parent
    val looks = gt?.let { looksOf(ctx, it) }
    ctx.log.info("GtLooks: ${gt?.name} paint ${colorNames[option(looks, "paint", colors.size)]}, " +
        "shape ${shapeNames[option(looks, "shape", shapeNames.size)]}")
    ctx.events.on("looks.changed") { _ -> apply(ctx) }
    if (gt != null && gt.name.startsWith("Net_")) for (e in listOf("net.playerChanged", "net.playerLeft")) ctx.events.on(e) { _ -> apply(ctx) }
}
