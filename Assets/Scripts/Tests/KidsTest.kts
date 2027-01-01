// TEST Kids (Test_Kids, a copy of Title on its Garage page, CB-42): the scenario presses the row Kid ten times and every kid comes, the last one is Alex again.
// Then every kid in turn with each hat and each gear: what shows is theirs; and with a copilot behind them, who is the next kid and holds a broad pilot (Phil) further apart.
// The picks are not saved: nobody presses Back.

val kids = listOf("Alex", "Mel", "Tina", "Dave", "Gab", "Fred", "Coco", "Marc", "Ben", "Phil")
val own = mapOf("Alex" to setOf("Hat", "HairHat"), "Tina" to setOf("Hair", "Band"), "Marc" to setOf("Hair", "Muffs"), "Ben" to setOf("Hat", "HairHat", "Phones"),
    "Fred" to setOf("Hat", "HairHat"), "Coco" to setOf("Hat", "HairHat"), "Phil" to setOf("Hat", "HairHat"))
val gear = listOf(setOf(), setOf("Scarf_Ring", "Scarf_Tail"), setOf("Pack_Bag", "Pack_Roll"), setOf("Cape_Cloth"))
val picked = ArrayList<String>()
val fails = ArrayList<String>()
var look = -1
var wait = 0
var done = false

fun on(ctx: ScriptContext, seat: String) = ctx.scene.find("Player")!!.children.filter { it.name == seat }
fun who(e: ScriptEntity?) = kids.firstOrNull { k -> e?.children?.any { it.name == k } == true }

// What kid shows with hat h (Helmet, Own, Viking, Crown, None) and gear g.
fun want(kid: String, h: Int, g: Int): Set<String> {
    val under = if (kid == "Phil") "Hair" else "HairHat"
    val crowned = if (kid in setOf("Alex", "Coco", "Marc")) "HairHat" else "Hair"
    val head = listOf(setOf("Helmet", under), own[kid] ?: setOf("Hat", "HairHat", "Goggles"), setOf("Helmet", under, "Viking_HornL", "Viking_HornR"), setOf(crowned, "Crown_Band", "Crown_Gem"), setOf("Hair"))[h]
    return head + gear[g] + (if (kid == "Alex") setOf("Lenses") else if (kid == "Tina") setOf("Glasses", "Lenses") else setOf())
}

onUpdate { ctx, _ ->
    if (done) return@onUpdate
    if (look < 0) {
        who(on(ctx, "Rider").firstOrNull())?.let { if (picked.lastOrNull() != it) picked.add(it) }
        if (picked.size < 11) { if (++wait > 900) { fails.add("picked only $picked"); finish(ctx) }; return@onUpdate }
        if (picked != kids + "Alex") fails.add("picked $picked")
        ctx.saves.data["mode"] = "doubles"
    } else {
        if (++wait < 3) return@onUpdate
        val kid = kids[look / 8]
        val riders = on(ctx, "Rider")
        val shows = riders.firstOrNull()?.children?.filter { it.active }?.map { it.name }?.toSet()?.minus(kid)
        val n = look % 8
        if (riders.size != 1 || who(riders[0]) != kid || shows != want(kid, if (n < 5) n else 1, if (n < 5) 0 else n - 4)) fails.add("look $n of $kid: ${riders.size} ${who(riders.firstOrNull())} $shows")
        val behind = on(ctx, "Gunner")
        val broad = behind.firstOrNull()?.getComponent(ScriptAnimator::class)?.getFloat("broad")
        if (behind.size != 1 || who(behind[0]) != kids[(look / 8 + 1) % 10] || broad != (if (kid == "Phil") 1f else 0f)) fails.add("behind $kid: ${behind.map { who(it) }} broad $broad")
    }
    wait = 0
    if (++look == 80) { finish(ctx); return@onUpdate }
    val n = look % 8
    ctx.saves.data["looks"] = mapOf("kid" to look / 8, "hat" to (if (n < 5) n else 1), "gear" to (if (n < 5) 0 else n - 4))
    ctx.events.emit("looks.changed", "test")
}

fun finish(ctx: ScriptContext) {
    done = true
    if (fails.isEmpty()) ctx.log.info("TEST Kids: PASS all ten picked, each in every hat and gear, a copilot behind each") else fails.forEach { ctx.log.error("TEST Kids: FAIL $it") }
}
