//! Domain logic: no GTK here, so it is tested without a display (policy impl-app).

pub fn title() -> &'static str {
    "{{name}}"
}

#[cfg(test)]
mod tests {
    #[test]
    fn title_names_the_app() {
        assert_eq!(super::title(), "{{name}}");
    }
}
