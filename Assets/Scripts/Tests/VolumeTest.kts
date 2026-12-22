// TEST Volume (Test_Volume): the volume set in Options comes back at the next start. Writes the slot as a run that chose
// 40 % left it, forgets the session's values, then opens Test_Board (a copy of Title): MenuTest.kts there checks it.

var frame = 0

onUpdate { ctx, _ ->
    frame++
    if (frame == 1) {
        ctx.saves.data["volume"] = 0.4f
        ctx.saves.data["volume.base"] = ctx.game.masterVolume
        ctx.saves.data["volume.expected"] = 40
        if (!ctx.saves.save("menu_test")) ctx.log.error("TEST Volume: FAIL cannot save")
    }
    if (frame == 10) {
        for (key in listOf("volume", "volume.base", "volume.expected", "progress")) ctx.saves.data[key] = null
        ctx.scene.load("Test_Board")
    }
}
