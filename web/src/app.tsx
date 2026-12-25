import { createRouter } from "@solidjs/router";
import { Errored } from "solid-js";

import { Failure } from "./layout/failure.tsx";
import { Frame } from "./layout/frame.tsx";
import { DataPage } from "./pages/data.tsx";
import { FindingsPage } from "./pages/findings.tsx";
import { GapsPage } from "./pages/gaps.tsx";
import { HomePage } from "./pages/home.tsx";
import { MethodPage } from "./pages/method.tsx";
import { MissingPage } from "./pages/missing.tsx";
import { QuestionPage } from "./pages/question.tsx";
import { QuestionsPage } from "./pages/questions.tsx";
import { StudyPage } from "./pages/study.tsx";

const Router = createRouter({
  routes: [
    { path: "/", component: HomePage },
    { path: "/hallazgos", component: FindingsPage },
    { path: "/preguntas", component: QuestionsPage },
    { path: "/preguntas/:slug", component: QuestionPage },
    { path: "/estudios/:id", component: StudyPage },
    { path: "/vacios", component: GapsPage },
    { path: "/datos", component: DataPage },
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
