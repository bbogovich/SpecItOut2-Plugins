//! {{name}} application state and logic. No GUI import: the egui layer reads this state and calls
//! these methods, and everything here is tested headless (policy impl-app).

/// The application's state.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AppState {
    pub title: String,
    pub items: Vec<String>,
}

impl Default for AppState {
    fn default() -> Self {
        Self { title: "{{name}}".into(), items: Vec::new() }
    }
}

impl AppState {
    /// Add an item; blank input is ignored. Returns whether anything was added.
    pub fn add(&mut self, item: &str) -> bool {
        let item = item.trim();
        if item.is_empty() {
            return false;
        }
        self.items.push(item.to_string());
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blank_items_are_ignored() {
        let mut s = AppState::default();
        assert!(!s.add("  "));
        assert!(s.add(" First "));
        assert_eq!(s.items, vec!["First".to_string()]);
    }
}
