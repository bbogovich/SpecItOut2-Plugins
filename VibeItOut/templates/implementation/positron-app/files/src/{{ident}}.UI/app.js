// Web components and CSS, no framework (policy impl-positron).
class AppRoot extends HTMLElement {
  connectedCallback() { this.attachShadow({ mode: "open" }).innerHTML = "<h1>{{name}}</h1>"; }
}
customElements.define("app-root", AppRoot);
