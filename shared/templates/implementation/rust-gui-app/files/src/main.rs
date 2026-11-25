//! The egui adapter: draws `AppState` and forwards user actions to it. No application rules here.

use eframe::egui;
use {{pkg}}_core::AppState;

struct App {
    state: AppState,
    draft: String,
}

impl eframe::App for App {
    fn ui(&mut self, ui: &mut egui::Ui, _frame: &mut eframe::Frame) {
        egui::CentralPanel::default().show(ui, |ui| {
            ui.heading(&self.state.title);
            ui.horizontal(|ui| {
                let edit = ui.text_edit_singleline(&mut self.draft);
                let enter = edit.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter));
                if (ui.button("Add").clicked() || enter) && self.state.add(&self.draft) {
                    self.draft.clear();
                }
            });
            for item in &self.state.items {
                ui.label(item);
            }
        });
    }
}

fn main() -> eframe::Result {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default().with_title("{{name}}").with_inner_size([480.0, 360.0]),
        ..Default::default()
    };
    eframe::run_native(
        "{{name}}",
        options,
        Box::new(|_cc| Ok(Box::new(App { state: AppState::default(), draft: String::new() }))),
    )
}
