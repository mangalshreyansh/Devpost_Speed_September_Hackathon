import Image from "next/image";
import Link from "next/link";
import { ArrowIcon, Brand, DarpanMark, SparkIcon } from "@/components/Brand";

const LEARN_HREF = "/learn";

const steps = [
  {
    number: "01",
    title: "Expose the rule",
    copy: "Show your working. AI reads messy reasoning while 102 executable misconception models keep the learning mirror grounded.",
    tone: "coral",
  },
  {
    number: "02",
    title: "Meet your mirror",
    copy: "Arjun receives a fresh problem and faithfully repeats your exact faulty procedure. He will defend it until you explain why it breaks.",
    tone: "blue",
  },
  {
    number: "03",
    title: "Prove it transferred",
    copy: "A new problem checks whether the idea changed—not whether you merely persuaded the AI to agree with you.",
    tone: "teal",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-canvas text-navy">
      <section className="relative isolate min-h-[760px] overflow-hidden border-b border-navy/10 lg:min-h-[820px]">
        <Image
          src="/darpan-hero.png"
          alt="A study desk and reflective glass showing two paths of reasoning"
          fill
          priority
          sizes="100vw"
          className="-z-20 object-cover object-[68%_center]"
        />
        <div className="absolute inset-0 -z-10 bg-[linear-gradient(90deg,rgba(250,247,240,0.99)_0%,rgba(250,247,240,0.96)_34%,rgba(250,247,240,0.70)_57%,rgba(250,247,240,0.10)_100%)]" />
        <div className="absolute inset-x-0 top-0 -z-10 h-44 bg-gradient-to-b from-canvas/90 to-transparent" />

        <header className="mx-auto flex w-full max-w-[1240px] items-center justify-between px-5 py-5 sm:px-8 lg:px-10">
          <Brand />
          <nav className="hidden items-center gap-8 md:flex" aria-label="Primary navigation">
            <a href="#how" className="nav-link">How it works</a>
            <a href="#architecture" className="nav-link">The intelligence</a>
            <Link href="/teacher" className="nav-link">For teachers</Link>
          </nav>
          <Link href={LEARN_HREF} className="button-secondary hidden sm:inline-flex">
            Enter DARPAN
            <ArrowIcon />
          </Link>
        </header>

        <div className="mx-auto flex min-h-[585px] w-full max-w-[1240px] items-center px-5 pb-24 pt-10 sm:px-8 lg:px-10 lg:pb-28">
          <div className="max-w-[700px]">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-coral/20 bg-white/75 px-3.5 py-2 shadow-sm backdrop-blur-md">
              <SparkIcon className="h-4 w-4 text-coral" />
              <span className="font-display text-[0.68rem] font-bold uppercase tracking-[0.16em] text-coral-deep">
                A diagnostic AI classmate
              </span>
            </div>

            <h1 className="text-balance font-display text-[2.75rem] font-bold leading-[0.98] tracking-[-0.055em] text-navy sm:text-6xl lg:text-[4.8rem]">
              Your mistakes know more than your answers do.
            </h1>
            <p className="mt-7 max-w-[620px] font-prose text-[1.17rem] leading-[1.7] text-slate sm:text-[1.28rem]">
              DARPAN finds the faulty rule underneath your working, gives it to
              an AI classmate, and asks you to teach them out of it. No lecture.
              No answer shortcut. Just understanding you can prove.
            </p>

            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Link href={LEARN_HREF} className="button-primary group">
                Start with a problem
                <span className="grid h-7 w-7 place-items-center rounded-full bg-white/15 transition-transform group-hover:translate-x-0.5">
                  <ArrowIcon />
                </span>
              </Link>
              <a href="#how" className="inline-flex items-center gap-2 px-2 py-3 font-display text-sm font-semibold text-navy transition-colors hover:text-coral-deep">
                See how the mirror works
                <span aria-hidden>↓</span>
              </a>
            </div>

            <div className="mt-10 flex flex-wrap items-center gap-x-7 gap-y-3 text-[0.78rem] text-slate">
              <TrustItem>102 executable misconceptions</TrustItem>
              <TrustItem>Fresh transfer check</TrustItem>
              <TrustItem>No sign-up required</TrustItem>
            </div>
          </div>
        </div>

        <div className="absolute inset-x-0 bottom-0 border-t border-white/35 bg-navy/90 text-white backdrop-blur-xl">
          <div className="mx-auto grid max-w-[1240px] grid-cols-3 divide-x divide-white/10 px-5 sm:px-8 lg:px-10">
            <HeroStat value="102" label="executable misconception rules" />
            <HeroStat value="24" label="mathematical categories" />
            <HeroStat value="3" label="evidence stages per repair" />
          </div>
        </div>
      </section>

      <main>
        <section id="how" className="px-5 py-24 sm:px-8 lg:py-32">
          <div className="mx-auto max-w-[1160px]">
            <div className="grid gap-10 lg:grid-cols-[0.72fr_1.28fr] lg:items-end">
              <div>
                <p className="eyebrow">The learning loop</p>
                <h2 className="mt-4 text-balance font-display text-4xl font-bold leading-[1.05] tracking-[-0.04em] sm:text-5xl">
                  Stop correcting the answer. Repair the rule.
                </h2>
              </div>
              <p className="max-w-[640px] font-prose text-lg leading-relaxed text-slate lg:justify-self-end">
                A red cross tells a learner almost nothing. DARPAN identifies
                the procedure that produced it, turns that procedure into a
                believable peer, and makes the learner do the intellectual work.
              </p>
            </div>

            <div className="mt-14 grid gap-5 lg:grid-cols-3">
              {steps.map((step) => (
                <article key={step.number} className="feature-card group">
                  <div className={`feature-orb feature-orb-${step.tone}`}>
                    {step.number}
                  </div>
                  <h3 className="mt-8 font-display text-xl font-bold tracking-[-0.025em]">
                    {step.title}
                  </h3>
                  <p className="mt-3 font-prose text-[1.02rem] leading-relaxed text-slate">
                    {step.copy}
                  </p>
                  <div className="mt-8 h-px bg-navy/8" />
                  <span className="mt-5 inline-flex items-center gap-2 font-display text-xs font-bold uppercase tracking-[0.12em] text-navy/55">
                    Evidence, not encouragement
                  </span>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="architecture" className="relative overflow-hidden bg-navy px-5 py-24 text-white sm:px-8 lg:py-28">
          <div className="absolute -right-32 -top-40 h-[520px] w-[520px] rounded-full border border-white/10" />
          <div className="absolute -right-20 -top-28 h-[390px] w-[390px] rounded-full border border-coral/25" />
          <div className="mx-auto grid max-w-[1160px] gap-14 lg:grid-cols-[1fr_0.95fr] lg:items-center">
            <div>
              <p className="eyebrow text-coral-light">Not another chatbot</p>
              <h2 className="mt-4 max-w-[700px] text-balance font-display text-4xl font-bold leading-[1.06] tracking-[-0.04em] sm:text-5xl">
                The model speaks. The engine decides what it believes.
              </h2>
              <p className="mt-6 max-w-[660px] font-prose text-lg leading-relaxed text-white/70">
                Arjun cannot quietly become correct because a prompt drifted.
                Symbolic execution fixes his arithmetic, a constrained language
                model gives it a human voice, and a probabilistic learner model
                tracks whether the misconception returns.
              </p>
              <Link href={LEARN_HREF} className="mt-8 inline-flex items-center gap-3 font-display text-sm font-bold text-white hover:text-coral-light">
                Experience the architecture
                <ArrowIcon />
              </Link>
            </div>

            <div className="rounded-[2rem] border border-white/12 bg-white/[0.06] p-5 shadow-2xl backdrop-blur-sm sm:p-7">
              <IntelligenceRow index="01" title="Symbolic diagnosis" copy="Runs candidate procedures against the learner’s actual work." status="offline" />
              <IntelligenceRow index="02" title="Constrained AI peer" copy="Understands the explanation without owning the arithmetic." status="guarded" />
              <IntelligenceRow index="03" title="Misconception tracing" copy="Models the probability that a faulty rule still persists." status="adaptive" last />
            </div>
          </div>
        </section>

        <section className="px-5 py-20 sm:px-8 lg:py-24">
          <div className="mx-auto flex max-w-[1160px] flex-col items-start justify-between gap-8 rounded-[2rem] border border-navy/10 bg-white p-8 shadow-[0_28px_80px_-46px_rgba(16,44,79,0.42)] sm:p-12 lg:flex-row lg:items-center">
            <div className="flex max-w-[720px] items-start gap-5">
              <DarpanMark className="hidden h-14 w-14 shrink-0 sm:block" />
              <div>
                <p className="eyebrow">Ready to see your reasoning?</p>
                <h2 className="mt-3 font-display text-3xl font-bold tracking-[-0.035em] sm:text-4xl">
                  The first mistake is the beginning, not the result.
                </h2>
              </div>
            </div>
            <Link href={LEARN_HREF} className="button-primary shrink-0">
              Open DARPAN
              <ArrowIcon />
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-navy/10 bg-white/60 px-5 py-7 sm:px-8">
        <div className="mx-auto flex max-w-[1160px] flex-wrap items-center justify-between gap-4">
          <Brand compact />
          <p className="font-display text-xs text-muted">
            Built on MalruleLib · designed for understanding, not answer delivery
          </p>
        </div>
      </footer>
    </div>
  );
}

function TrustItem({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-2 font-display font-medium">
      <span className="grid h-4 w-4 place-items-center rounded-full bg-teal text-[0.58rem] font-bold text-white">✓</span>
      {children}
    </span>
  );
}

function HeroStat({ value, label }: { value: string; label: string }) {
  return (
    <div className="px-3 py-5 text-center sm:px-6 sm:py-6">
      <span className="block font-display text-xl font-bold sm:text-2xl">{value}</span>
      <span className="mt-1 block font-display text-[0.58rem] uppercase tracking-[0.11em] text-white/55 sm:text-[0.67rem]">
        {label}
      </span>
    </div>
  );
}

function IntelligenceRow({ index, title, copy, status, last }: { index: string; title: string; copy: string; status: string; last?: boolean }) {
  return (
    <div className={`grid gap-4 py-5 sm:grid-cols-[42px_1fr_auto] sm:items-center ${last ? "" : "border-b border-white/10"}`}>
      <span className="font-mono text-xs text-coral-light">{index}</span>
      <div>
        <h3 className="font-display text-base font-bold">{title}</h3>
        <p className="mt-1 font-prose text-sm leading-relaxed text-white/58">{copy}</p>
      </div>
      <span className="w-fit rounded-full border border-white/12 bg-white/[0.06] px-2.5 py-1 font-display text-[0.6rem] font-bold uppercase tracking-[0.12em] text-white/60">
        {status}
      </span>
    </div>
  );
}
