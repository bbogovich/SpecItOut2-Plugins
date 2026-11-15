import { test } from "node:test";
import assert from "node:assert/strict";
import { title } from "./title.js";

test("falls back to the app name", () => assert.equal(title(), "{{name}}"));
