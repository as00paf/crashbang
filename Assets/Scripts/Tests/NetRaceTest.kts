// TEST NetRace (Test_NetRace: a copy of Bluebird whose online GTs ride by themselves): on every game of the session
// - NetRoster: the offline GTs are away, each crew's GT is on the grid, this player's GT is theirs and followed;
// - NetLooks: every GT and rider shows its player's looks (set by NetLobbyTest);
// - NetMoves: every other player's GT really moves down the run here, without jumping back and forth;
// - NetSteal: the second player rides up beside another GT and tackles it; after every steal each game shows every rider
//   on the right GT with their own looks, and the camera still follows this player;
// - NetLand (CB-11): after NetFoot, the third player kicks Net_2 and comes down on them from above: every game saw that steal, once
//   the host allowed it, and shows the same rider on each GT;
// - NetFoot (CB-10): the host's rider and the first client's fall far from their own GTs, each beside the other's: both take
//   the GT they are at, one after the other or one of them and the other resets. Every game saw both riders on foot, where
//   their GTs were not, sees both seated again, and shows the same rider on each GT;
// - NetFinish: every crew has a result, the same list on every game, and the standings panel shows them;
// - NetAct (when an attack happened): both sides of it are GTs of the match.
// Events in: gt.on_foot, gt.seated, gt.knocked_off, snowball.hit, gt.kicked, gt.steal, results.shown.

var t = 0f
var roster = false
var looked = false
var moves = false
var finish = false
var shown = false
var acts = 0
val low = HashMap<String, Float>()          // the lowest z each GT was seen at
val lastBack = HashMap<String, Float>()
var backs = 0
var resets = 0

val sled = HashMap<String, Int>()           // GT -> the id of the Body its rider sits on, as the steals should have it
val rider = HashMap<String, Int>()
val steals = ArrayList<String>()
var stealCheckIn = -1f
var stealTold = false
var tryIn = -1f
var tackleIn = -1f
var racing = false
fun partOf(ctx: ScriptContext, g: ScriptEntity, name: String) = ctx.scene.findAll(name).filter { it.parent?.id == g.id }.map { it.id }

fun stealing(ctx: ScriptContext, gts: List<ScriptEntity>, dt: Float) {
    if (sled.isEmpty() && t > 3f) for (g in gts) { sled[g.name] = partOf(ctx, g, "Body").single(); rider[g.name] = partOf(ctx, g, "Rider").single() }
    val me = gts.firstOrNull { rides(ctx, it) } ?: return
    // Player 1 (the first client) forces one, however the pack rides.
    if (racing && ctx.net.localPlayer.id == 1 && steals.none { it.startsWith(me.name + " ") }) {
        tryIn -= dt
        if (tryIn <= 0f) {
            tryIn = 3f
            tackleIn = 0.1f
            val other = gts.firstOrNull { it.name != me.name } ?: return
            val p = other.transform.position
            val body = me.getComponent(ScriptRigidBody::class) ?: return
            val v = other.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
            body.teleport(Vector3f(p.x + (if (p.x > 0f) -2.4f else 2.4f), p.y + 0.2f, p.z), Vector3f(0f, 180f, 0f))
            body.linearVelocity = Vector3f(v)
        }
        if (tackleIn > 0f) { tackleIn -= dt; if (tackleIn <= 0f) ctx.events.emit("gt.tackle", mapOf("attacker" to me.name)) }
    }
    if (stealCheckIn <= 0f) return
    stealCheckIn -= dt
    if (stealCheckIn > 0f || stealTold) return
    val wrong = gts.filter { partOf(ctx, it, "Body") != listOf(sled[it.name]) || partOf(ctx, it, "Rider") != listOf(rider[it.name]) }.map { it.name }
    val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
    if (wrong.isNotEmpty() || cam != (if (me.name in afoot) "Feet" else me.name)) { stealTold = true; ctx.log.error("TEST NetSteal: FAIL after $steals: wrong $wrong, camera on $cam") }
    else if (steals.any { it.startsWith("Net_2 ") }) { stealTold = true; ctx.log.info("TEST NetSteal: PASS $steals") }
}

val walked = HashMap<String, Float>()        // GT -> how far from it its rider was seen
val afoot = HashSet<String>()
val lastFeet = HashMap<String, Vector3f>()
var footAt = -1f                    // when this game's rider was knocked off for NetFoot
var footStep = 0
var movedUp = false
var takes = 0
var footTold = false
fun footing(ctx: ScriptContext, gts: List<ScriptEntity>) {
    val pair = gts.take(2)
    for (g in pair) lastFeet[g.name]?.let { if (g.name in afoot) walked[g.name] = maxOf(walked[g.name] ?: 0f, it.distance(g.transform.position)) }
    val me = pair.firstOrNull { rides(ctx, it) }
    // Far enough from each other that each rider's nearest GT will be the other's: Net_2 goes 25 m back up first.
    if (racing && me?.name == "Net_2" && raceT > 12.5f && !movedUp && me.name !in afoot) {
        movedUp = true
        val p = me.transform.position
        val z = pair[0].transform.position.z + 25f
        val hit = ctx.physics.raycastHit(Vector3f(p.x, p.y + 25f, z), Vector3f(p.x, p.y - 25f, z))
        me.getComponent(ScriptRigidBody::class)?.teleport(Vector3f(p.x, (hit?.point?.y ?: p.y) + 0.5f, z), Vector3f(0f, 180f, 0f))
    }
    if (racing && me != null && raceT > 13f && footStep == 0 && me.name !in afoot) {
        footStep = 1
        footAt = t
        ctx.events.emit("gt.knock", mapOf("target" to me.name, "by" to me.name))
    }
    // Both lie in the snow: each empty GT goes to a place beside the other rider.
    if (footStep == 1 && t > footAt + 0.8f && me != null) {
        footStep = 2
        val at = lastFeet[pair.first { it.name != me.name }.name] ?: return
        // To the side of them: before them lies their own GT, which would push this one along when it goes.
        val x = at.x + (if (at.x > 0f) -3.5f else 3.5f)
        val hit = ctx.physics.raycastHit(Vector3f(x, at.y + 8f, at.z), Vector3f(x, at.y - 20f, at.z))
        val body = me.getComponent(ScriptRigidBody::class)
        body?.teleport(Vector3f(x, (hit?.point?.y ?: at.y) + 0.5f, at.z), Vector3f(0f, 180f, 0f))
        body?.linearVelocity = Vector3f()
    }
    if (footTold || raceT < 27f) return
    footTold = true
    val far = pair.filter { (walked[it.name] ?: 0f) > 2.5f }.size
    val wrong = gts.filter { partOf(ctx, it, "Body") != listOf(sled[it.name]) || partOf(ctx, it, "Rider") != listOf(rider[it.name]) }.map { it.name }
    if (far == 2 && takes > 0 && wrong.isEmpty() && pair.none { it.name in afoot && t - (since[it.name] ?: t) > 11f })
        ctx.log.info("TEST NetFoot: PASS seen on foot $walked, $takes free GTs taken")
    else ctx.log.error("TEST NetFoot: FAIL seen on foot $walked, still $afoot, $takes taken, wrong $wrong")
}
var lastDrop = -9f
var landed = ""
var landCheckIn = -1f
fun landing(ctx: ScriptContext, gts: List<ScriptEntity>, dt: Float) {
    val me = gts.firstOrNull { rides(ctx, it) } ?: return
    if (landed.isEmpty() && raceT > 28f && ctx.net.localPlayer.id == 2 && me.name !in afoot && t > lastDrop + 1.5f) {
        val other = gts.firstOrNull { it.name == "Net_2" && it.name !in afoot } ?: return
        lastDrop = t
        val p = other.transform.position
        val v = other.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
        val body = me.getComponent(ScriptRigidBody::class) ?: return
        body.teleport(Vector3f(p.x, p.y + 2.2f, p.z), Vector3f(0f, 180f, 0f))
        body.linearVelocity = speeds[other.name]?.let { Vector3f(it) } ?: Vector3f(v)
        ctx.events.emit("net.act", mapOf("event" to "gt.kicked", "data" to mapOf("target" to other.name, "attacker" to me.name)))
    }
    if (landCheckIn <= 0f) return
    landCheckIn -= dt
    if (landCheckIn > 0f) return
    val wrong = gts.filter { partOf(ctx, it, "Body") != listOf(sled[it.name]) || partOf(ctx, it, "Rider") != listOf(rider[it.name]) }.map { it.name }
    if (wrong.isEmpty()) ctx.log.info("TEST NetLand: PASS $landed") else ctx.log.error("TEST NetLand: FAIL $landed: wrong $wrong")
}
// How fast the other games' GTs go here (they report no velocity).
val speeds = HashMap<String, Vector3f>()
val seen = HashMap<String, Pair<Float, Vector3f>>()
fun measure(gts: List<ScriptEntity>) {
    for (g in gts) {
        val p = Vector3f(g.transform.position)
        val old = seen[g.name]
        if (old != null && t - old.first < 0.2f) continue
        if (old != null) speeds[g.name] = Vector3f(p).sub(old.second).div(t - old.first)
        seen[g.name] = t to p
    }
}
val since = HashMap<String, Float>()
var raceT = 0f

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun crews(ctx: ScriptContext) = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>) ?: listOf<Any?>()

fun rides(ctx: ScriptContext, e: ScriptEntity) =
    ((crews(ctx)[e.name.removePrefix("Net_").toInt() - 1] as List<*>).first() as Number).toInt() == ctx.net.localPlayer.id

onCreate { ctx ->
    for (e in listOf("snowball.hit", "gt.kicked", "gt.steal")) ctx.events.on(e) { acts++ }
    for (e in listOf("gt.reset", "gt.steal", "gt.knocked_off")) ctx.events.on(e) { resets++ }
    ctx.events.on("gt.on_foot") { m ->
        val map = m as Map<*, *>
        val p = (map["at"] as List<*>).map { (it as Number).toFloat() }
        if (afoot.add(map["racer"].toString())) since[map["racer"].toString()] = t
        lastFeet[map["racer"].toString()] = Vector3f(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> afoot.remove((m as Map<*, *>)["racer"].toString()) }
    ctx.events.on("race.state") { s -> racing = s == "racing"; tryIn = 5f }
    ctx.events.on("gt.stolen") { m ->
        val thief = (m as Map<*, *>)["thief"].toString()
        val target = m["target"].toString()
        steals.add("$thief takes $target")
        if (m["take"] == true) takes++
        sled[thief] = sled.getValue(target).also { sled[target] = sled.getValue(thief) }
        stealCheckIn = 1f
    }
    ctx.events.on("gt.steal") { m ->
        if ((m as Map<*, *>)["leap"] != null && landed.isEmpty()) { landed = "${m["thief"]} lands on ${m["target"]}"; landCheckIn = 1f }
    }
    ctx.events.on("results.shown") { shown = true }
}

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline) return@onUpdate
    t += dt
    val n = crews(ctx).size
    val gts = (1..n).mapNotNull { ctx.scene.find("Net_$it") }
    stealing(ctx, gts, dt)
    if (racing) raceT += dt
    measure(gts)
    landing(ctx, gts, dt)
    footing(ctx, gts)
    if (!roster && t > 3f) {
        roster = true
        val mine = gts.filter { rides(ctx, it) }
        val z = gts.map { it.transform.position.z }
        val away = listOf("Player", "Racer_1", "Racer_2", "Racer_3", "Racer_4", "Racer_5").all { ctx.scene.find(it)?.active == false }
        val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
        if (n >= 2 && mine.size == 1 && cam == mine[0].name && away && z.all { it > 280f && it < 302f })
            ctx.log.info("TEST NetRoster: PASS $n GTs on the grid, mine ${mine[0].name}")
        else ctx.log.error("TEST NetRoster: FAIL $n crews, mine ${mine.map { it.name }}, camera $cam, away $away, z $z")
    }
    if (!looked && t > 3f) {
        looked = true
        val kids = listOf("Alex", "Mel", "Tina", "Dave", "Gab", "Fred", "Coco", "Marc", "Ben", "Phil")
        val wrong = gts.withIndex().filter { (i, g) ->
            val id = ((crews(ctx)[i] as List<*>)[0] as Number).toInt()
            fun child(n: String) = ctx.scene.findAll(n).firstOrNull { it.parent?.id == g.id }
            fun worn(n: String) = child("Rider")?.children?.firstOrNull { it.name == n }
            fun color(e: ScriptEntity?) = e?.getComponent(ScriptMaterial::class)?.color
            val hats = listOf(mapOf("Tina" to "Band", "Marc" to "Muffs")[kids[(id + 6) % 10]] ?: "Hat", "Viking_HornL", "Crown_Band")          // NetLobbyTest.kts dressed them
            val kid = (ctx.net.player(id)?.data?.get("looks") as? Map<*, *>)?.get("kid")
            kid != (id + 6) % 10 || kids.any { (worn(it) != null) != (it == kids[(id + 6) % 10]) } ||
                hats.withIndex().any { (h, n) -> worn(n)?.active != (h == id % 3) } || listOf(hats[0], "Helmet").any { color(worn(it)) == null || color(worn(it)) == color(child("Body")) } ||
                listOf("Body", "Rocket_Seat", "Shark_Seat", "Retro_Seat", "Comet_Seat").withIndex().any { (s, n) -> child(n)?.active != (s == 1 + id % 4) } ||
                listOf("Steer", "Rocket_Steer", "Shark_Steer", "Retro_Steer", "Comet_Steer").withIndex().any { (s, n) -> child(n)?.active != (s == (id + 2) % 5) } ||
                child("Rocket_Nose")?.active != (id % 3 == 1) || child("Shark_Nose")?.active != (id % 3 == 2) || child("Ski")?.active != false ||
                child("Retro_Ski")?.active != (id % 2 == 0) || child("Comet_Ski")?.active != (id % 2 == 1) || child("Rocket_Frame")?.active != (id % 2 == 1)
        }.map { it.value.name }
        if (wrong.isEmpty()) ctx.log.info("TEST NetLooks: PASS each of the $n riders wears their own looks, on their own mixed sled")
        else ctx.log.error("TEST NetLooks: FAIL wrong looks on $wrong")
    }
    for (g in gts) {
        val z = g.transform.position.z
        val l = low[g.name] ?: z
        // One move back is drawn over a few frames; before GO the GTs are put on the grid.
        if (z > l + 1.5f && t > 2f && !rides(ctx, g)) {
            if (t - (lastBack[g.name] ?: -9f) > 0.5f) backs++
            lastBack[g.name] = t
        }
        low[g.name] = z
    }
    if (!moves && t > 25f) {
        moves = true
        val down = gts.count { it.transform.position.z < 200f }
        // A GT goes back up the run only when it was put back at a gate, or its seat was stolen.
        if (down == n && backs <= resets * 2 + 2) ctx.log.info("TEST NetMoves: PASS $down GTs on their way, $backs jumps back for $resets resets")
        else ctx.log.error("TEST NetMoves: FAIL $down of $n GTs moved, $backs jumps back for $resets resets: $low")
    }
    val results = (ctx.net.shared["results"] as? List<*>) ?: listOf<Any?>()
    if (!finish && results.size == n && shown) {
        finish = true
        val panel = ui(ctx, "OnlineResults")?.visible == true && ui(ctx, "ResultsPanel")?.visible == false
        val row = ctx.scene.find("StandingRow$n")?.getComponent(ScriptUiText::class)
        if (panel && row?.visible == true) ctx.log.info("TEST NetFinish: PASS $results, last row ${row.args}, $acts attacks")
        else ctx.log.error("TEST NetFinish: FAIL panel $panel, row ${row?.visible} ${row?.args}")
    }
}
