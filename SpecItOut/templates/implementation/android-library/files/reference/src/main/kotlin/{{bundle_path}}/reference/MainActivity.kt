package {{bundle}}.reference

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import {{bundle}}.{{ident}}

/** The reference app: each requirement's main use of the library, through the public API only. */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { ReferenceScreen() } }
    }
}

@Composable
fun ReferenceScreen() {
    val text = when (val r = {{ident}}().describe("reference")) {
        is {{ident}}.Result.Success -> r.text
        is {{ident}}.Result.Failure -> r.error.toString()
    }
    Text(text)
}
