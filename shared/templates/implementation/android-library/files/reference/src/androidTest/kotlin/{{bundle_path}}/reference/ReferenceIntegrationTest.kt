package {{bundle}}.reference

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import {{bundle}}.{{ident}}
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Integration tests: the public API exactly as the reference app uses it, on a device or emulator. */
@RunWith(AndroidJUnit4::class)
class ReferenceIntegrationTest {
    @get:Rule
    val compose = createComposeRule()

    @Test
    fun referenceUsageWorks() {
        assertTrue({{ident}}().describe("reference") is {{ident}}.Result.Success)
    }

    @Test
    fun referenceScreenShowsTheDescription() {
        compose.setContent { ReferenceScreen() }
        compose.onNodeWithText("{{name}}: reference").assertExists()
    }
}
