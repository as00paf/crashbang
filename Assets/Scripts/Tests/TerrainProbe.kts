// Logs the ground height along the course centre line and across it (a development probe, not shipped).
// @param fromZ: Float = 300.0
// @param toZ: Float = -300.0
// @param stepZ: Float = 50.0
// @param xs: String = -60,-25,0,25,60

var done = false

onUpdate { ctx, dt ->
    if (done) return@onUpdate
    done = true
    val fromZ = ctx.properties["fromZ"]?.toFloatOrNull() ?: 300f
    val toZ = ctx.properties["toZ"]?.toFloatOrNull() ?: -300f
    val stepZ = ctx.properties["stepZ"]?.toFloatOrNull() ?: 50f
    val xs = (ctx.properties["xs"] ?: "0").split(",").map { it.trim().toFloat() }
    var z = fromZ
    while (z >= toZ - 0.01f) {
        val row = xs.joinToString(" ") { x ->
            val h = ctx.physics.raycastHit(Vector3f(x, 600f, z), Vector3f(x, -600f, z))
            if (h == null) "x=$x:none" else "x=$x:" + "%.1f".format(h.point.y)
        }
        ctx.log.info("PROBE z=$z $row")
        z -= stepZ
    }
}
