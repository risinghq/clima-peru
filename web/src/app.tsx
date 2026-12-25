import { createRouter } from "@solidjs/router";
import { Errored } from "solid-js";

import { listFindings, readEvidence, readOverview, readQuestion, readStudy } from "./api.ts";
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
import { apiSearch, parseQuery } from "./search/query.ts";

// Each route reads its data when a link to it is pointed at or pressed, so the page has its
// words when it opens.
const Router = createRouter({
  routes: [
    {
      path: "/",
      component: HomePage,
      preload: () => void Promise.allSettled([readOverview(), readEvidence()]),
    },
    {
      path: "/hallazgos",
      component: FindingsPage,
      preload: ({ location }) => void listFindings(apiSearch(parseQuery(location.query))),
    },
    { path: "/preguntas", component: QuestionsPage, preload: () => void readOverview() },
    {
      path: "/preguntas/:slug",
      component: QuestionPage,
      preload: ({ params }) => void readQuestion(params.slug ?? ""),
    },
    {
      path: "/estudios/:id",
      component: StudyPage,
      preload: ({ params }) => void readStudy(params.id ?? ""),
    },
    { path: "/vacios", component: GapsPage, preload: () => void readEvidence() },
    { path: "/datos", component: DataPage, preload: () => void readOverview() },
    { path: "/metodo", component: MethodPage, preload: () => void readOverview() },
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
