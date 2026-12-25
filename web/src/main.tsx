import "@risinghq/ui/theme.css";
import "@risinghq/ui/theme/components.css";
import "@fontsource/young-serif/400.css";
import "@fontsource-variable/instrument-sans";
import "./brand.css";
import { render } from "@solidjs/web";

import { App } from "./app.tsx";

render(() => <App />, document.getElementById("app")!);
