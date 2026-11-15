# Native Windows

**Language and UI.** C# on the current .NET LTS; WinUI 3 for new apps (created from the Visual Studio
template), WPF where the SDK-only path or existing code requires it. MVVM with
CommunityToolkit.Mvvm-style source generators only if the project accepts that dependency; otherwise
plain `INotifyPropertyChanged` view models.

**Build.** `Directory.Build.props` sets `Nullable` enabled, `TreatWarningsAsErrors`, and the latest
recommended analyzers. The core is a class library with no UI references; tests use xUnit.

**Distribution.** MSIX packaging, signed. Per-user data in `%LOCALAPPDATA%`; settings through the
platform's settings API; no registry writes except what packaging declares.

**Platform.** Follow Fluent design and Windows app guidelines: keyboard access everywhere, high-contrast
themes, narrator labels, per-monitor DPI awareness.
