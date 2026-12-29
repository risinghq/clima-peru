import "@risinghq/ui/theme.css";
import "@risinghq/ui/theme/components.css";
import "@fontsource/young-serif/400.css";
import "@fontsource-variable/instrument-sans";
import "./brand.css";
import { hydrate, render } from "@solidjs/web";

import { App } from "./app.tsx";

const root = document.getElementById("app")!;

// `vite dev` has no Worker to write the page first.
const start = root.hasChildNodes() ? hydrate : render;
start(() => <App />, root);
