import "@risinghq/ui/theme.css";
import "@risinghq/ui/theme/components.css";
import "@risinghq/ui/theme/fonts.css";
import "@fontsource-variable/petrona";
import "./brand.css";
import { render } from "@solidjs/web";

import { App } from "./app.tsx";

render(() => <App />, document.getElementById("app")!);
