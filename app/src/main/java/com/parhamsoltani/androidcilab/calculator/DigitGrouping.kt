package com.parhamsoltani.androidcilab.calculator

private val NUMBER = Regex("""([0-9]+)(\.[0-9]*)?""")

/** Adds a comma between every three digits before the decimal point. For display only. */
fun groupDigits(expression: String): String = NUMBER.replace(expression) { match ->
    val integerPart = match.groupValues[1].reversed().chunked(3).joinToString(",").reversed()
    integerPart + match.groupValues[2]
}
