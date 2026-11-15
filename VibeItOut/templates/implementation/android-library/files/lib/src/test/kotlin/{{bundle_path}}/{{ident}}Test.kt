package {{bundle}}

import kotlin.test.Test
import kotlin.test.assertEquals

/** Unit tests: may reach internals (same module). Run on the JVM: `./gradlew :lib:testDebugUnitTest`. */
class {{ident}}Test {
    @Test
    fun normaliseTrims() {
        assertEquals("x", normalise("  x "))
    }

    @Test
    fun emptyInputIsAnError() {
        assertEquals({{ident}}.Result.Failure({{ident}}Error.Empty), {{ident}}().describe(" "))
    }
}
