// <app-greeting name="…">: a custom element with shadow DOM. Text goes in through textContent only,
// never innerHTML (Trusted Types is enforced by the page's CSP).
import { greetingFor } from '../core/greeting.js';

export class AppGreeting extends HTMLElement {
  static observedAttributes = ['name'];

  #heading;

  constructor() {
    super();
    const root = this.attachShadow({ mode: 'open' });
    const style = document.createElement('link');
    style.rel = 'stylesheet';
    style.href = new URL('./app-greeting.css', import.meta.url).href;
    this.#heading = document.createElement('h1');
    root.append(style, this.#heading);
  }

  connectedCallback() {
    this.#render();
  }

  attributeChangedCallback() {
    this.#render();
  }

  #render() {
    this.#heading.textContent = greetingFor(this.getAttribute('name'));
  }
}

customElements.define('app-greeting', AppGreeting);
