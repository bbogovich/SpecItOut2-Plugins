//! macOS: inside a .app bundle (tools/build_macos_app.py) the working directory is `/`, so assets are
//! found relative to Contents/Resources instead.

pub fn init() {
    let Ok(exe) = std::env::current_exe() else { return };
    // .../Name.app/Contents/MacOS/<binary>  ->  .../Name.app/Contents/Resources
    if let Some(resources) = exe.parent().and_then(|d| d.parent()).map(|c| c.join("Resources")) {
        if resources.join("assets").is_dir() {
            let _ = std::env::set_current_dir(resources);
        }
    }
}
