const { contextBridge } = require("electron");

// The only bridge from the renderer to the main process: an explicit, minimal API.
contextBridge.exposeInMainWorld("app", { name: "{{name}}" });
