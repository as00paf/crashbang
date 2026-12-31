// The player GT's looks and the rider's (cosmetic only), from ctx.saves.data["looks"], a map of option indexes: the GT's
// paint, trim (runner colour), shape (a whole sled) and one key a slot (steering, seat, nose, skis, frame: which sled's part; without one, the shape's), the rider's jacket, helmet (colour; 0 is the GT's paint), hat (on the
// helmet) and gear (scarf, backpack, cape: in the GT's paint). Put it on a child of the GT (Looks):
// it styles its parent's parts (the sled's are in `slots`, CB-15: a script cannot change a mesh, so a GT holds every part of every sled and shows those chosen;
// Helmet, Rider, and what the rider wears, named <option>_<part>: Beanie_Pom, Scarf_Ring...) and
// shows the gunner (Gunner, GunnerHelmet) in doubles. It also publishes the catalogue the Garage shows, in
// ctx.saves.data["looks.catalog"]: per option key the names, and "<key>.stars" the stars each one needs. A slot has one of each per sled and "<slot>.as": the first
// sled with the same part (the Rocket's skis are the Classic's), which is the one the Garage offers.
// Online (CB-6), on a GT of the pool (Net_1..n): the looks its pilot sent ("looks" in their player data), or, for a
// player who never opened the Garage, a paint of the GT's own so the pack can be told apart. The gunner of a duo wears their own jacket and helmet.
// Events in: net.playerChanged, net.playerLeft, looks.changed (re-apply: the Garage changed ctx.saves.data["looks"], or Title loaded them).

val colorNames = listOf("Yellow", "Blue", "Red", "Green", "White", "Black", "Grey", "Purple")         // saves keep the index: new ones go at the end
val colors = listOf(
    Vector4f(1f, 0.78f, 0.17f, 1f), Vector4f(0.18f, 0.44f, 0.85f, 1f), Vector4f(0.86f, 0.2f, 0.18f, 1f),
    Vector4f(0.2f, 0.7f, 0.3f, 1f), Vector4f(0.95f, 0.96f, 0.98f, 1f), Vector4f(0.08f, 0.09f, 0.11f, 1f),
    Vector4f(0.55f, 0.59f, 0.63f, 1f), Vector4f(0.5f, 0.36f, 0.82f, 1f))
val shapeNames = listOf("Classic", "Rocket", "Shark", "Retro", "Comet")
val shapeStars = listOf(0, 2, 4, 6, 8)
val hatNames = listOf("None", "Beanie", "Viking", "Crown")
val hatStars = listOf(0, 0, 3, 8)
val gearNames = listOf("None", "Scarf", "Pack", "Cape")
val gearStars = listOf(0, 0, 2, 5)
val defaults = mapOf("paint" to 0, "trim" to 1, "jacket" to 1, "shape" to 0, "helmet" to 0, "hat" to 0, "gear" to 0)
// What each slot of the sled can be, in the order of shapeNames: the parts that show. Made by Tools/course.py (every_part) from the modeler's table
// (docs/models/gt_shapes.md); every part fits every other. Strut and Brake are on every sled.
val classicSkis = listOf("RunnerL", "RunnerR", "Ski")
val slots = mapOf(
    "steering" to listOf(listOf("Steer"), listOf("Rocket_Steer"), listOf("Shark_Steer"), listOf("Retro_Steer", "Retro_Bar"), listOf("Comet_Steer", "Comet_Grips")),
    "seat" to listOf(listOf("Body"), listOf("Rocket_Seat"), listOf("Shark_Seat"), listOf("Retro_Seat", "Retro_Pads"), listOf("Comet_Seat", "Comet_Pads")),
    "nose" to listOf(listOf(), listOf("Rocket_Nose", "Rocket_Trim"), listOf("Shark_Nose", "Shark_Fin"), listOf(), listOf()),
    "skis" to listOf(classicSkis, classicSkis, classicSkis, listOf("Retro_RunnerL", "Retro_RunnerR", "Retro_Ski"), listOf("Comet_RunnerL", "Comet_RunnerR", "Comet_Ski")),
    "frame" to listOf(listOf("Frame"), listOf("Rocket_Frame"), listOf("Frame"), listOf("Frame"), listOf("Comet_Frame")))
val paintParts = listOf("Body", "Rocket_Seat", "Shark_Seat", "Retro_Seat", "Comet_Seat", "Comet_Pads", "Rocket_Nose", "Shark_Fin")
val trimParts = slots.getValue("skis").flatten().distinct() + listOf("Rocket_Steer", "Comet_Steer")
// What the rider can wear, by the option that shows it.
val parts = mapOf(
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

// Which sled a slot's part comes from: its own key, else the whole sled's.
fun slot(looks: Map<*, *>?, key: String) =
    (looks?.get(key) as? Number)?.toInt()?.takeIf { it in shapeNames.indices } ?: option(looks, "shape", shapeNames.size)

fun assemble(ctx: ScriptContext, gt: ScriptEntity, looks: Map<*, *>?) {
    for ((key, sleds) in slots) {
        val chosen = sleds[slot(looks, key)]
        for (p in sleds.flatten().distinct()) part(ctx, gt, p)?.active = p in chosen
    }
}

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
    for (p in trimParts) paint(ctx, gt, p, trim)
    val jacket = colors[option(looks, "jacket", colors.size)]
    paint(ctx, gt, "Rider", jacket)
    paint(ctx, gt, "Helmet", helmetColor(looks, paintColor))
    for (p in coloured) paint(ctx, gt, p, paintColor)
    val gunner = crew(ctx, gt)?.let { sent(ctx, it, 1) } ?: looks
    paint(ctx, gt, "Gunner", colors[option(gunner, "jacket", colors.size)])
    paint(ctx, gt, "GunnerHelmet", helmetColor(gunner, paintColor))
    assemble(ctx, gt, looks)
    choose(ctx, gt, hatNames, option(looks, "hat", hatNames.size))
    choose(ctx, gt, gearNames, option(looks, "gear", gearNames.size))
    val mode = ctx.saves.data["mode"]
    val duo = mode == "doubles" || (mode == "standing" && ctx.saves.data["duo"] == true && gt.name == "Player")
    val doubles = (crew(ctx, gt)?.count { ctx.net.player(it) != null } ?: if (duo) 2 else 1) > 1
    part(ctx, gt, "Gunner")?.active = doubles
    part(ctx, gt, "GunnerHelmet")?.active = doubles
}

onCreate { ctx ->
    val slotOptions = slots.flatMap { (key, sleds) ->
        val same = sleds.map { sleds.indexOf(it) }                          // a part needs the stars of its sled, the first that has it
        listOf(key to shapeNames.mapIndexed { i, n -> if (sleds[i].isEmpty()) "None" else n }, "$key.stars" to same.map { shapeStars[it] }, "$key.as" to same)
    }
    ctx.saves.data["looks.catalog"] = hashMapOf<String, Any?>(*slotOptions.toTypedArray(),
        "paint" to colorNames, "trim" to colorNames, "jacket" to colorNames, "helmet" to listOf("Match") + colorNames,
        "shape" to shapeNames, "shape.stars" to shapeStars, "hat" to hatNames, "hat.stars" to hatStars,
        "gear" to gearNames, "gear.stars" to gearStars)
    ctx.entity.parent?.children?.forEach { own[it.name] = it }
    slots.values.flatten().flatten().distinct().filter { it !in own }.let { if (it.isNotEmpty()) ctx.log.warn("GtLooks: ${ctx.entity.parent?.name} has no $it") }
    apply(ctx)
    val gt = ctx.entity.parent
    val looks = gt?.let { looksOf(ctx, it) }
    ctx.log.info("GtLooks: ${gt?.name} paint ${colorNames[option(looks, "paint", colors.size)]}, " +
        slots.keys.joinToString { "$it ${shapeNames[slot(looks, it)]}" })
    ctx.events.on("looks.changed") { _ -> apply(ctx) }
    if (gt != null && gt.name.startsWith("Net_")) for (e in listOf("net.playerChanged", "net.playerLeft")) ctx.events.on(e) { _ -> apply(ctx) }
}
