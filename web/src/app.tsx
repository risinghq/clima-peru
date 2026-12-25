import { createRouter } from "@solidjs/router";
import { Errored } from "solid-js";

import { Failure } from "./layout/failure.tsx";
import { Frame } from "./layout/frame.tsx";
import { HomePage } from "./pages/home.tsx";
import { MethodPage } from "./pages/method.tsx";
import { MissingPage } from "./pages/missing.tsx";
import { StudiesPage } from "./pages/studies.tsx";
import { StudyPage } from "./pages/study.tsx";

const Router = createRouter({
  routes: [
    { path: "/", component: HomePage },
    { path: "/estudios", component: StudiesPage },
    { path: "/estudios/:id", component: StudyPage },
    { path: "/metodo", component: MethodPage },
    { path: "*rest", component: MissingPage },
  ],
});

export function App() {
  return (
    <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
      <Router>{(props) => <Frame>{props.children}</Frame>}</Router>
    </Errored>
  );
}
