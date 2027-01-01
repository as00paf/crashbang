// The looks of a GT (cosmetic only), from ctx.saves.data["looks"], a map of option indexes: its paint, trim (runner colour), shape (a whole sled) and one key a
// slot (steering, seat, nose, skis, frame: which sled's part; without one, the shape's). What its riders wear is in Riders.kts. Put it on a child of the GT (Looks):
// it styles its parent's parts (in `slots`, CB-15: a script cannot change a mesh, so a GT holds every part of every sled and shows those chosen) and moves the
// GT's one pair of grips to the steering that shows (`grips`, CB-16). It also publishes the catalogue the Garage shows, in
// ctx.saves.data["looks.catalog"]: per option key the names, and "<key>.stars" the stars each one needs. A slot has one of each per sled and "<slot>.as": the first
// sled with the same part (the Rocket's skis are the Classic's), which is the one the Garage offers.
// Online (CB-6), on a GT of the pool (Net_1..n): the looks its pilot sent ("looks" in their player data), or, for a
// player who never opened the Garage, a paint of the GT's own so the pack can be told apart.
// The Title loads every part ahead (`sledFiles`, CB-44), as Riders.kts does the kids.
// Events out: ahead.loaded (the Title only). Events in: ahead.ask, net.playerChanged, net.playerLeft, looks.changed (re-apply: the Garage changed ctx.saves.data["looks"], or Title loaded them).

val colorNames = listOf("Yellow", "Blue", "Red", "Green", "White", "Black", "Grey", "Purple")         // saves keep the index: new ones go at the end
val colors = listOf(
    Vector4f(1f, 0.78f, 0.17f, 1f), Vector4f(0.18f, 0.44f, 0.85f, 1f), Vector4f(0.86f, 0.2f, 0.18f, 1f),
    Vector4f(0.2f, 0.7f, 0.3f, 1f), Vector4f(0.95f, 0.96f, 0.98f, 1f), Vector4f(0.08f, 0.09f, 0.11f, 1f),
    Vector4f(0.55f, 0.59f, 0.63f, 1f), Vector4f(0.5f, 0.36f, 0.82f, 1f))
val shapeNames = listOf("Classic", "Rocket", "Shark", "Retro", "Comet")
val shapeStars = listOf(0, 2, 4, 6, 8)
val defaults = mapOf("paint" to 0, "trim" to 1, "shape" to 0)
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
// Every file the sleds are made of, the rivals' colours too: what a race shows.
val sledFiles = listOf(
    "Assets/Models/GT/brake.glb", "Assets/Models/GT/comet_grips.glb", "Assets/Models/GT/comet_pads.glb", "Assets/Models/GT/comet_runner.glb", "Assets/Models/GT/comet_runner_r.glb",
    "Assets/Models/GT/comet_seat.glb", "Assets/Models/GT/comet_ski.glb", "Assets/Models/GT/comet_steer.glb", "Assets/Models/GT/frame.glb", "Assets/Models/GT/retro_bar.glb",
    "Assets/Models/GT/retro_pads.glb", "Assets/Models/GT/retro_runner.glb", "Assets/Models/GT/retro_seat.glb", "Assets/Models/GT/retro_ski.glb", "Assets/Models/GT/retro_steer.glb",
    "Assets/Models/GT/rocket_nose.glb", "Assets/Models/GT/rocket_seat.glb", "Assets/Models/GT/rocket_steer.glb", "Assets/Models/GT/rocket_trim.glb", "Assets/Models/GT/runner.glb",
    "Assets/Models/GT/seat.glb", "Assets/Models/GT/shark_fin.glb", "Assets/Models/GT/shark_nose.glb", "Assets/Models/GT/shark_seat.glb", "Assets/Models/GT/shark_steer.glb",
    "Assets/Models/GT/ski.glb", "Assets/Models/GT/steer.glb", "Assets/Models/GT/strut.glb", "Assets/Materials/gt_dark.skmat", "Assets/Materials/gt_detail.skmat",
    "Assets/Materials/gt_grip.skmat", "Assets/Materials/gt_leaf.skmat", "Assets/Materials/gt_metal.skmat", "Assets/Materials/gt_shell.skmat", "Assets/Materials/gt_ski.skmat",
    "Assets/Materials/gt_ski_gloss.skmat", "Assets/Materials/gt_soft.skmat", "Assets/Materials/gt_tubes.skmat", "Assets/Materials/gt_tubes_white.skmat", "Assets/Materials/gt_wheel.skmat",
    "Assets/Materials/seat_player.skmat", "Assets/Materials/seat_net.skmat", "Assets/Materials/seat_racer_1.skmat", "Assets/Materials/shell_racer_1.skmat", "Assets/Materials/seat_racer_2.skmat",
    "Assets/Materials/leaf_racer_3.skmat", "Assets/Materials/shell_racer_3.skmat", "Assets/Materials/seat_racer_4.skmat", "Assets/Materials/shell_racer_4.skmat", "Assets/Materials/seat_racer_5.skmat",
    "Assets/Materials/ghost.skmat")
// Where GripL and GripR go on each steering, in the order of shapeNames: place, then turn in degrees, from the point the steering turns about. Printed by Tools/riders.py grips.
val grips = listOf(
    listOf(floatArrayOf(0.353f, 0.3284f, -0.3539f, 140f, -90f, 0f), floatArrayOf(-0.353f, 0.3284f, -0.3539f, 140f, 90f, 0f)),
    listOf(floatArrayOf(0.35f, 0.3411f, -0.3123f, 140f, -90f, 0f), floatArrayOf(-0.35f, 0.3411f, -0.3123f, 140f, 90f, 0f)),
    listOf(floatArrayOf(0.312f, 0.4204f, -0.3266f, 140f, -90f, 0f), floatArrayOf(-0.312f, 0.4204f, -0.3266f, 140f, 90f, 0f)),
    listOf(floatArrayOf(0.385f, 0.5368f, -0.413f, 109.9f, 0f, 0f), floatArrayOf(-0.385f, 0.5368f, -0.413f, 109.9f, -0f, 0f)),
    listOf(floatArrayOf(0.33f, 0.3685f, -0.3092f, 140f, -90f, 0f), floatArrayOf(-0.33f, 0.3685f, -0.3092f, 140f, 90f, 0f)))

// A part of this GT, as they were at the start: after a steal (Brawl.kts) the GT's own parts are under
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

// Which sled a slot's part comes from: its own key, else the whole sled's.
fun slot(looks: Map<*, *>?, key: String) =
    (looks?.get(key) as? Number)?.toInt()?.takeIf { it in shapeNames.indices } ?: option(looks, "shape", shapeNames.size)

fun assemble(ctx: ScriptContext, gt: ScriptEntity, looks: Map<*, *>?) {
    for ((key, sleds) in slots) {
        val chosen = sleds[slot(looks, key)]
        for (p in sleds.flatten().distinct()) part(ctx, gt, p)?.active = p in chosen
    }
    val held = slot(looks, "steering")
    for (g in part(ctx, gt, "Grips")?.children ?: listOf()) {
        val i = listOf("GripL", "GripR").indexOf(g.name)
        if (i < 0) g.name = shapeNames[held]                       // tells Riders.kts which bar it is
        else grips[held][i].let { g.transform.position.set(it[0], it[1], it[2]); g.transform.rotation.set(it[3], it[4], it[5]) }
    }
}

fun apply(ctx: ScriptContext) {
    val gt = ctx.entity.parent ?: return
    val looks = looksOf(ctx, gt)
    val paintColor = colors[option(looks, "paint", colors.size)]
    for (p in paintParts) paint(ctx, gt, p, paintColor)
    val trim = colors[option(looks, "trim", colors.size)]
    for (p in trimParts) paint(ctx, gt, p, trim)
    assemble(ctx, gt, looks)
}

// In the Title, behind its pages. `asked`: somebody waits to leave.
var ahead: ScriptPreload? = null
var asked = false
fun loadAhead(ctx: ScriptContext) {
    ctx.events.on("ahead.ask") { _ -> if (ahead?.ready != false) ctx.events.emit("ahead.loaded", "sleds") else asked = true }
    ahead = ctx.scene.preload(sledFiles) { done ->
        if (done.failures.isEmpty()) ctx.log.info("GtLooks: every part is loaded ahead") else ctx.log.warn("GtLooks: could not load ahead ${done.failures}")
        if (asked) ctx.events.emit("ahead.loaded", "sleds")
    }
}

onCreate { ctx ->
    if (ctx.scene.find("GarageCanvas") != null) loadAhead(ctx)
    val slotOptions = slots.flatMap { (key, sleds) ->
        val same = sleds.map { sleds.indexOf(it) }                          // a part needs the stars of its sled, the first that has it
        listOf(key to shapeNames.mapIndexed { i, n -> if (sleds[i].isEmpty()) "None" else n }, "$key.stars" to same.map { shapeStars[it] }, "$key.as" to same)
    }
    val riders = (ctx.saves.data["looks.catalog"] as? Map<*, *>) ?: mapOf<String, Any?>()          // Riders.kts adds theirs, before or after this
    ctx.saves.data["looks.catalog"] = HashMap<Any?, Any?>(riders).also {
        it.putAll(mapOf(*slotOptions.toTypedArray(), "paint" to colorNames, "trim" to colorNames, "shape" to shapeNames, "shape.stars" to shapeStars))
    }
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
