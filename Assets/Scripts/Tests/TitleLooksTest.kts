// TEST TitleLooks (Test_Looks: a copy of Title with the slot looks_test): after a start the title shows the GT and the rider
// of the saved profile, not the default ones (CB-22). Writes a profile with a red GT and a green hat, forgets the
// session's values and opens the title again, as when the game starts.

var frame = 0

fun near(c: Vector4f?, r: Float, g: Float, b: Float) =
    c != null && Math.abs(c.x - r) < 0.02f && Math.abs(c.y - g) < 0.02f && Math.abs(c.z - b) < 0.02f
fun color(ctx: ScriptContext, part: String) =
    ctx.scene.find("Player")?.children?.firstOrNull { it.name == part }?.getComponent(ScriptMaterial::class)?.color

onUpdate { ctx, _ ->
    frame++
    val second = ctx.saves.data["test.looks"] != null       // came back with the profile
    if (frame == 3 && !second) {
        ctx.saves.data["progress"] = hashMapOf<String, Any?>()
        ctx.saves.data["looks"] = hashMapOf<String, Any?>("paint" to 2, "helmet" to 4)
        ctx.saves.data["test.looks"] = true
        if (!ctx.saves.save("looks_test")) ctx.log.error("TEST TitleLooks: FAIL cannot save")
        for (key in listOf("progress", "looks", "test.looks")) ctx.saves.data[key] = null
        ctx.scene.load("Test_Looks")
    }
    if (frame == 3 && second) {
        ctx.saves.delete("looks_test")
        val gt = color(ctx, "Body")
        val rider = ctx.scene.find("Rider")?.children?.firstOrNull { it.name == "Hat" }?.getComponent(ScriptMaterial::class)?.color
        if (near(gt, 0.86f, 0.2f, 0.18f) && near(rider, 0.2f, 0.7f, 0.3f)) ctx.log.info("TEST TitleLooks: PASS red GT, green hat")
        else ctx.log.error("TEST TitleLooks: FAIL GT $gt, rider $rider, saved looks ${ctx.saves.data["looks"]}")
    }
}
