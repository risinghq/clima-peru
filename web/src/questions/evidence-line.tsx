import type { QuestionLink } from "../api.ts";
import { count, studies } from "../format.ts";

const points = (amount: number) => (amount === 1 ? "un punto" : `${count(amount)} puntos`);

const years = ({ first_year, last_year }: QuestionLink) =>
  first_year === last_year ? `de ${first_year}` : `de ${first_year} a ${last_year}`;

/** How much an answer rests on: its studies, how they were read, and whether they agree. */
export function EvidenceLine(props: { question: QuestionLink }) {
  const words = () => {
    const { studies: total, full_texts, disputed } = props.question;
    const read = full_texts === 1 ? "uno leído completo" : `${count(full_texts)} leídos completos`;
    return [
      `${studies(total)} ${years(props.question)}, ${read}.`,
      disputed ? `No coinciden en ${points(disputed)}.` : "",
    ].join(" ");
  };

  return <span class="evidence-line">{words()}</span>;
}
