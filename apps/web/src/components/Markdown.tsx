import { Fragment, type ReactNode } from "react";

// Solo genera elementos de React: el texto nunca se interpreta como HTML y los enlaces se muestran como texto.

function inline(text: string): ReactNode[] {
  return text.split(/(`[^`]+`|\*\*[^*]+\*\*|\*[^*\s][^*]*\*)/g).map((part, index) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code key={index} className="rounded bg-deep px-1 py-0.5 font-mono text-[12px] text-ai">
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={index} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }
    return <Fragment key={index}>{part}</Fragment>;
  });
}

export function Markdown({ source, document = false }: { source: string; document?: boolean }) {
  const blocks: ReactNode[] = [];
  const lines = source.replace(/\r\n/g, "\n").split("\n");
  let index = 0;
  while (index < lines.length) {
    const line = lines[index];
    if (line.trim().startsWith("```")) {
      const code: string[] = [];
      index += 1;
      while (index < lines.length && !lines[index].trim().startsWith("```")) {
        code.push(lines[index]);
        index += 1;
      }
      index += 1;
      blocks.push(
        <pre key={blocks.length} className="overflow-x-auto rounded-lg bg-deep p-3 font-mono text-xs text-slate-200">
          {code.join("\n")}
        </pre>,
      );
      continue;
    }
    if (/^\s*---+\s*$/.test(line)) {
      blocks.push(<hr key={blocks.length} className="border-edge" />);
      index += 1;
      continue;
    }
    const heading = /^(#{1,4})\s+(.*)$/.exec(line);
    if (heading) {
      const size = (document ? ["text-2xl", "text-lg", "text-base", "text-sm"] : ["text-lg", "text-base", "text-sm", "text-sm"])[
        heading[1].length - 1
      ];
      blocks.push(
        <p key={blocks.length} className={`${size} mt-3 font-semibold text-white first:mt-0`}>
          {inline(heading[2])}
        </p>,
      );
      index += 1;
      continue;
    }
    if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const items: string[] = [];
      while (index < lines.length && /^\s*([-*]|\d+\.)\s+/.test(lines[index])) {
        items.push(lines[index].replace(/^\s*([-*]|\d+\.)\s+/, ""));
        index += 1;
      }
      const List = ordered ? "ol" : "ul";
      blocks.push(
        <List key={blocks.length} className={`${ordered ? "list-decimal" : "list-disc"} space-y-1 pl-5`}>
          {items.map((item, position) => (
            <li key={position}>{inline(item)}</li>
          ))}
        </List>,
      );
      continue;
    }
    if (!line.trim()) {
      index += 1;
      continue;
    }
    const paragraph: string[] = [];
    while (
      index < lines.length &&
      lines[index].trim() &&
      !/^\s*---+\s*$/.test(lines[index]) &&
      !/^(#{1,4})\s/.test(lines[index]) &&
      !/^\s*([-*]|\d+\.)\s+/.test(lines[index]) &&
      !lines[index].trim().startsWith("```")
    ) {
      paragraph.push(lines[index].trim());
      index += 1;
    }
    blocks.push(<p key={blocks.length}>{inline(paragraph.join(" "))}</p>);
  }
  return (
    <div className={document ? "space-y-3 text-[15px] leading-7 text-slate-200" : "space-y-2 text-sm leading-6 text-slate-300"}>
      {blocks}
    </div>
  );
}
