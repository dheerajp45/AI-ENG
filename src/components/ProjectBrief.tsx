import Link from "next/link";
import { Checklist } from "@/components/Checklist";
import { CopyButton } from "@/components/CopyButton";
import { Crumb } from "@/components/Crumb";
import { Icon } from "@/components/Icon";
import { ProjectFeeders } from "@/components/ModuleLessons";
import { OnThisPage, type PageSection } from "@/components/OnThisPage";
import { Pager } from "@/components/Pager";
import { lessonLinks, projectName, type FlagIdea, type FlagSection, type Module, type Project } from "@/lib/content";

const IDEA_FIELDS: [keyof FlagIdea, string][] = [
  ["problem", "Problem and who has it"],
  ["hard", "Hard engineering"],
  ["metrics", "Metrics"],
  ["baseline", "Baseline"],
  ["uniqueness", "What already exists"],
  ["stack", "Suggested stack"],
];

/** "3a. What makes a project good" → "What makes a project good" */
const plainTitle = (title: string) => title.replace(/^\d+[a-z]\.\s*/, "");

function Ideas({ ideas }: { ideas: FlagIdea[] }) {
  const links = lessonLinks();
  return (
    <ol className="ideas">
      {ideas.map((idea) => (
        <li key={idea.name}>
          <details>
            <summary>
              <strong>{idea.name.replace(/^\d+\.\s*/, "")}</strong>
              <Icon name="chevron" />
            </summary>
            <dl className="facts">
              {IDEA_FIELDS.map(([key, label]) => (
                <div key={key}>
                  <dt>{label}</dt>
                  <dd>{idea[key]}</dd>
                </div>
              ))}
              <div>
                <dt>Lessons it uses</dt>
                <dd>
                  {idea.topics.split(/,\s*/).map((id, i) => {
                    const to = links.get(id.trim());
                    return (
                      <span key={id}>
                        {i > 0 && ", "}
                        {to ? <Link href={to.href}>{to.title}</Link> : id}
                      </span>
                    );
                  })}
                </dd>
              </div>
            </dl>
          </details>
        </li>
      ))}
    </ol>
  );
}

function Section({ project, section }: { project: Project; section: FlagSection }) {
  const ideas = section.id === "flag-ideas" ? project.ideas : undefined;
  return (
    <section id={section.id}>
      <details className="fold" open>
        <summary>
          <h2>{plainTitle(section.title)}</h2>
          <Icon name="chevron" />
        </summary>
        {section.intro && <p dangerouslySetInnerHTML={{ __html: section.intro }} />}
        {ideas ? (
          <Ideas ideas={ideas} />
        ) : (
          section.body && <div className="prose" dangerouslySetInnerHTML={{ __html: section.body }} />
        )}
        <Checklist id={`${project.id}::${section.id}`} items={section.checklist} />
      </details>
    </section>
  );
}

function MetricsTable({ metrics }: { metrics: string[] }) {
  const markdown = [
    "| Metric | Before | After | Change |",
    "| --- | --- | --- | --- |",
    ...metrics.map((m) => `| ${m.replaceAll("|", "\\|")} |  |  |  |`),
  ].join("\n");
  return (
    <section id="numbers">
      <h2>Fill this in with your real numbers</h2>
      <div className="with-action">
        <p>Copy this table into your project’s README, then measure before and after each change.</p>
        <CopyButton text={markdown} label="Copy the table as Markdown" name="Copy table" />
      </div>
      <div className="table-scroll" tabIndex={0} role="region" aria-label="Metrics to measure">
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>Before</th>
              <th>After</th>
              <th>Change</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m) => (
              <tr key={m}>
                <td>{m}</td>
                <td />
                <td />
                <td />
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function ProjectBrief({ module: mod, project }: { module: Module; project: Project }) {
  const flags = project.sections ?? [];
  const sections: PageSection[] = [
    { id: "brief", label: "The brief" },
    { id: "before", label: "Finish these first" },
    ...(project.features.length ? [{ id: "deliver", label: "Key deliverables" }] : []),
    ...flags.map((s) => ({ id: s.id, label: plainTitle(s.title).replace(/\s*\(.*\)$/, "") })),
    { id: "numbers", label: "Your numbers" },
  ];

  return (
    <div className="with-rail">
      <main id="main" className="column">
        <Crumb
          trail={[{ href: "/", label: "Modules" }, { href: `/modules/${mod.slug}`, label: mod.title }]}
          here={project.navLabel.split(" · ")[0]}
        />
        <h1>{projectName(project.title)}</h1>
        <p className="lead">
          {project.kind === "flagship"
            ? "The last build. One original system you can defend in an interview."
            : `Checkpoint project. Level: ${project.tier.toLowerCase()}.`}
        </p>

        <section id="brief">
          <h2>The brief</h2>
          <p dangerouslySetInnerHTML={{ __html: project.idea }} />
          <dl className="facts">
            <div>
              <dt>Real-life use</dt>
              <dd dangerouslySetInnerHTML={{ __html: project.useCase }} />
            </div>
            <div>
              <dt>What it uses</dt>
              <dd>{project.uses}</dd>
            </div>
            <div>
              <dt>Tech</dt>
              <dd>
                <ul className="tech">
                  {project.tech.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                </ul>
              </dd>
            </div>
            <div>
              <dt>Portfolio bar</dt>
              <dd>{project.bar}</dd>
            </div>
          </dl>
        </section>

        <section id="before">
          <h2>Finish these lessons first</h2>
          <ProjectFeeders id={project.id} />
        </section>

        {project.features.length > 0 && (
          <section id="deliver">
            <h2>Key deliverables</h2>
            <ul className="bullets">
              {project.features.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
          </section>
        )}

        {flags.map((s) => (
          <Section key={s.id} project={project} section={s} />
        ))}

        <MetricsTable metrics={project.metrics} />
        <Pager href={`/projects/${project.id}`} module={mod.title} />
      </main>
      <OnThisPage sections={sections} />
    </div>
  );
}
