import { title } from "../core/title.js";

// Web components and CSS, no framework (policy impl-electron).
class AppRoot extends HTMLElement {
  connectedCallback() {
    this.attachShadow({ mode: "open" }).innerHTML = `<h1>${title(window.app?.name)}</h1>`;
  }
}
customElements.define("app-root", AppRoot);
