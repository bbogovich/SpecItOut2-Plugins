use gtk::prelude::*;

fn main() -> gtk::glib::ExitCode {
    let app = gtk::Application::builder().application_id("{{bundle}}").build();
    app.connect_activate(|app| {
        let window = gtk::ApplicationWindow::builder()
            .application(app)
            .title({{lower}}::title())
            .default_width(640)
            .default_height(400)
            .build();
        window.present();
    });
    app.run()
}
