package {{bundle}}

/** Errors are typed and documented; the library never throws for bad input it can report. */
public sealed class {{ident}}Error {
    /** The input was empty after trimming. */
    public data object Empty : {{ident}}Error()
}

/** The library's entry type. Immutable, so safe to share between threads. */
public class {{ident}}(private val prefix: String = "{{name}}") {
    /** Describe [input], or return [{{ident}}Error.Empty]. */
    public fun describe(input: String): Result = normalise(input).let {
        if (it.isEmpty()) Result.Failure({{ident}}Error.Empty) else Result.Success("$prefix: $it")
    }

    /** The outcome of [describe]. */
    public sealed class Result {
        /** A description. */
        public data class Success(val text: String) : Result()
        /** A typed error. */
        public data class Failure(val error: {{ident}}Error) : Result()
    }
}

/** Internal helper: unit-tested in src/test, invisible to the reference app. */
internal fun normalise(s: String): String = s.trim()
