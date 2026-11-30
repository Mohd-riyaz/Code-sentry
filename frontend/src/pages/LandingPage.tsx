import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
    ArrowDown,
    ArrowRight,
    ArrowUpRight,
    Check,
    ChevronDown,
    Code2,
    FileSearch,
    GitBranch,
    GitPullRequest,
    Layers,
    LockKeyhole,
    Menu,
    ScanSearch,
    ShieldCheck,
    Sparkles,
    X,
} from 'lucide-react'

import './LandingPage.css'


const features = [
    {
        icon: GitPullRequest,
        number: '01',
        title: 'Start with the pull request',
        text: 'Choose an accessible repository and review its changes with the base and head revisions in view.',
    },
    {
        icon: ScanSearch,
        number: '02',
        title: 'See evidence in context',
        text: 'Explore findings from static analysis alongside the file, line, and surrounding code.',
    },
    {
        icon: Sparkles,
        number: '03',
        title: 'Explore a proposed fix',
        text: 'Request an AI explanation or patch when a provider is configured, then decide what to do.',
    },
    {
        icon: ShieldCheck,
        number: '04',
        title: 'Know what actually ran',
        text: 'See check results and their execution mode. Simulated results are clearly labeled.',
    },
]


const steps = [
    {
        number: '01',
        title: 'Connect & choose',
        text: 'Sign in and select a repository and pull request your GitHub App can access.',
    },
    {
        number: '02',
        title: 'Review the evidence',
        text: 'Inspect static-analysis findings and request AI assistance when configured.',
    },
    {
        number: '03',
        title: 'Decide what comes next',
        text: 'Review proposed patches and check results before taking action.',
    },
]


const faqs = [
    {
        question: 'What does CodeSentry review?',
        answer:
            'CodeSentry connects to GitHub pull requests and can run Ruff static analysis on available changed Python files. AI-assisted explanations and patch proposals depend on a configured provider.',
    },
    {
        question: 'Does CodeSentry change my repository automatically?',
        answer:
            'No. The current workflow is centered on reviewing proposed changes. GitHub write and review-publishing features are under development and should not be assumed available.',
    },
    {
        question: 'Does a passing check mean a patch is verified?',
        answer:
            'No. Results depend on which checks were configured and whether they actually ran. Simulated results are not verification; the current project keeps patch verification disabled.',
    },
    {
        question: 'Can it review private repositories?',
        answer:
            'The GitHub App can access repositories granted to its installation, subject to the signed-in user’s access. The current authentication flow is intended for local testing and still needs production review.',
    },
    {
        question: 'How is my code used by AI?',
        answer:
            'When an AI feature is used, selected code context is sent to the configured provider. Review that provider’s data handling and your organization’s policies before using sensitive repositories.',
    },
    {
        question: 'Is this a replacement for human review?',
        answer:
            'No. Findings and AI-generated suggestions can be incomplete or incorrect. A person should evaluate the evidence, proposed changes, and check results.',
    },
]


function Brand() {
    return (
        <Link
            to="/"
            className="cs-landing-brand"
            aria-label="CodeSentry home"
        >
            <span className="cs-landing-logo">
                <GitBranch size={19} aria-hidden="true" />
            </span>

            <span>
                code
                <span className="cs-landing-brand-accent">sentry</span>
                <span className="cs-landing-brand-dot">.</span>
            </span>
        </Link>
    )
}


function ReviewIllustration() {
    return (
        <div
            className="cs-visual"
            aria-label="Illustration of a pull request review using example data"
        >
            <div className="cs-orbit cs-orbit-one" aria-hidden="true" />
            <div className="cs-orbit cs-orbit-two" aria-hidden="true" />

            <div className="cs-review-window">
                <div className="cs-window-top">
                    <span className="cs-window-dots" aria-hidden="true">
                        <i />
                        <i />
                        <i />
                    </span>

                    <span>REVIEW WORKSPACE</span>
                    <span className="cs-window-demo">ILLUSTRATION</span>
                </div>

                <div className="cs-window-content">
                    <div className="cs-window-heading">
                        <span className="cs-window-icon">
                            <GitPullRequest size={18} aria-hidden="true" />
                        </span>

                        <div>
                            <strong>Improve request handling</strong>
                            <small>example-repo / pull request</small>
                        </div>

                        <span className="cs-pr-tag">Open</span>
                    </div>

                    <div className="cs-code-window">
                        <div className="cs-code-header">
                            <span>
                                <Code2 size={14} aria-hidden="true" />
                                request_handler.py
                            </span>

                            <span>Python</span>
                        </div>

                        <div className="cs-code-line">
                            <span>12</span>
                            <code>
                                <b>def</b> fetch_data(url):
                            </code>
                        </div>

                        <div className="cs-code-line cs-code-highlight">
                            <span>13</span>
                            <code>    response = requests.get(url)</code>
                        </div>

                        <div className="cs-code-line">
                            <span>14</span>
                            <code>
                                {'    '}
                                <b>return</b> response.json()
                            </code>
                        </div>
                    </div>

                    <div className="cs-finding">
                        <span className="cs-finding-icon">
                            <Sparkles size={16} aria-hidden="true" />
                        </span>

                        <div>
                            <div className="cs-finding-head">
                                <strong>Review suggestion</strong>
                                <span>EXAMPLE</span>
                            </div>

                            <p>
                                Consider setting a timeout to avoid waiting indefinitely.
                            </p>
                        </div>
                    </div>

                    <div className="cs-window-bottom">
                        <span>
                            <Check size={14} aria-hidden="true" />
                            Review evidence in context
                        </span>

                        <span>
                            VIEW FINDING
                            <ArrowRight size={13} aria-hidden="true" />
                        </span>
                    </div>
                </div>
            </div>

            <div className="cs-float-tag cs-float-top">
                <span className="cs-float-icon">
                    <FileSearch size={16} aria-hidden="true" />
                </span>

                <span>
                    <b>Context matters</b>
                    <small>Findings alongside code</small>
                </span>
            </div>

            <div className="cs-float-tag cs-float-bottom">
                <span className="cs-float-icon cs-float-green">
                    <ShieldCheck size={16} aria-hidden="true" />
                </span>

                <span>
                    <b>Human in control</b>
                    <small>Review before acting</small>
                </span>
            </div>
        </div>
    )
}


export function LandingPage() {
    const [menuOpen, setMenuOpen] = useState(false)

    const closeMenu = () => setMenuOpen(false)

    return (
        <div className="cs-landing">
            <a className="cs-skip" href="#main-content">
                Skip to content
            </a>

            <div
                className="cs-ambient cs-ambient-left"
                aria-hidden="true"
            />

            <div
                className="cs-ambient cs-ambient-right"
                aria-hidden="true"
            />

            <header className="cs-site-header">
                <div className="cs-nav-inner">
                    <Brand />

                    <nav
                        className="cs-desktop-nav"
                        aria-label="Landing page navigation"
                    >
                        <a href="#features">Features</a>
                        <a href="#workflow">How it works</a>
                        <a href="#research">Approach</a>
                        <a href="#faq">FAQ</a>
                    </nav>

                    <div className="cs-nav-actions">
                        <a
                            className="cs-github-link"
                            href="https://github.com/Mohd-riyaz/Code-Sentry"
                            target="_blank"
                            rel="noreferrer"
                        >
                            GitHub
                            <ArrowUpRight size={14} aria-hidden="true" />
                        </a>

                        <Link to="/dashboard" className="cs-btn cs-btn-nav">
                            Open workspace
                            <ArrowRight size={15} aria-hidden="true" />
                        </Link>
                    </div>

                    <button
                        className="cs-menu-toggle"
                        type="button"
                        aria-label={menuOpen ? 'Close navigation' : 'Open navigation'}
                        aria-expanded={menuOpen}
                        aria-controls="landing-mobile-nav"
                        onClick={() => setMenuOpen(!menuOpen)}
                    >
                        {menuOpen ? (
                            <X size={20} aria-hidden="true" />
                        ) : (
                            <Menu size={20} aria-hidden="true" />
                        )}
                    </button>
                </div>

                {menuOpen && (
                    <nav
                        id="landing-mobile-nav"
                        className="cs-mobile-nav"
                        aria-label="Mobile navigation"
                    >
                        <a href="#features" onClick={closeMenu}>
                            Features
                        </a>

                        <a href="#workflow" onClick={closeMenu}>
                            How it works
                        </a>

                        <a href="#research" onClick={closeMenu}>
                            Approach
                        </a>

                        <a href="#faq" onClick={closeMenu}>
                            FAQ
                        </a>

                        <Link to="/dashboard" onClick={closeMenu}>
                            Open workspace
                            <ArrowRight size={15} aria-hidden="true" />
                        </Link>
                    </nav>
                )}
            </header>

            <main id="main-content">
                <section className="cs-hero cs-wrap">
                    <div className="cs-hero-copy cs-enter">
                        <div className="cs-eyebrow">
                            <span className="cs-eyebrow-dot" />
                            AN EVIDENCE-FIRST REVIEW WORKSPACE
                        </div>

                        <h1>
                            Better code starts
                            <span>with a closer look.</span>
                        </h1>

                        <p className="cs-hero-description">
                            Bring your pull requests, findings, and proposed fixes into one
                            thoughtful workspace. CodeSentry helps you review the details
                            without losing sight of the bigger picture.
                        </p>

                        <div className="cs-hero-actions">
                            <Link to="/dashboard" className="cs-btn cs-btn-primary">
                                Explore the workspace
                                <ArrowRight size={17} aria-hidden="true" />
                            </Link>

                            <a href="#workflow" className="cs-btn cs-btn-secondary">
                                See how it works
                                <ArrowDown size={15} aria-hidden="true" />
                            </a>
                        </div>

                        <div className="cs-hero-foot">
                            <span>
                                <Check size={15} aria-hidden="true" />
                                GitHub-connected
                            </span>

                            <span>
                                <Check size={15} aria-hidden="true" />
                                Human-reviewed
                            </span>

                            <span>
                                <Check size={15} aria-hidden="true" />
                                Evidence in context
                            </span>
                        </div>
                    </div>

                    <div className="cs-enter cs-enter-delay">
                        <ReviewIllustration />
                    </div>
                </section>

                <div className="cs-ticker">
                    <div className="cs-wrap cs-ticker-inner">
                        <span>BUILT FOR A MORE THOUGHTFUL REVIEW</span>
                        <i />
                        <span>GITHUB PULL REQUESTS</span>
                        <i />
                        <span>STATIC ANALYSIS</span>
                        <i />
                        <span>AI-ASSISTED SUGGESTIONS</span>
                        <i />
                        <span>HUMAN DECISIONS</span>
                    </div>
                </div>

                <section id="features" className="cs-section cs-wrap">
                    <div className="cs-section-heading">
                        <div>
                            <div className="cs-kicker">
                                <span />
                                THE WORKSPACE
                            </div>

                            <h2>
                                A clearer view of
                                <br />
                                <em>every change.</em>
                            </h2>
                        </div>

                        <p>
                            From the first look at a pull request to the details behind a
                            finding, keep the information you need close at hand.
                        </p>
                    </div>

                    <div className="cs-feature-grid">
                        {features.map(({ icon: Icon, number, title, text }) => (
                            <article className="cs-feature-card" key={number}>
                                <div className="cs-feature-top">
                                    <span className="cs-feature-icon">
                                        <Icon size={21} aria-hidden="true" />
                                    </span>

                                    <span className="cs-feature-number">
                                        {number} / 04
                                    </span>
                                </div>

                                <h3>{title}</h3>
                                <p>{text}</p>
                                <span className="cs-feature-line" aria-hidden="true" />
                            </article>
                        ))}
                    </div>
                </section>

                <section
                    id="workflow"
                    className="cs-section cs-workflow-section"
                >
                    <div className="cs-wrap cs-workflow-layout">
                        <div>
                            <div className="cs-kicker">
                                <span />
                                HOW IT WORKS
                            </div>

                            <h2>
                                From pull request
                                <br />
                                to <em>perspective.</em>
                            </h2>

                            <p className="cs-section-lead">
                                A review is a conversation with the code. CodeSentry brings
                                its pieces together so you can make the next decision with
                                context.
                            </p>

                            <Link to="/dashboard" className="cs-inline-link">
                                Open your workspace
                                <ArrowRight size={16} aria-hidden="true" />
                            </Link>
                        </div>

                        <div className="cs-steps">
                            {steps.map((step) => (
                                <div className="cs-step" key={step.number}>
                                    <span className="cs-step-number">
                                        {step.number}
                                    </span>

                                    <div>
                                        <h3>{step.title}</h3>
                                        <p>{step.text}</p>
                                    </div>

                                    <ArrowUpRight
                                        size={17}
                                        className="cs-step-arrow"
                                        aria-hidden="true"
                                    />
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                <section id="research" className="cs-section cs-wrap">
                    <div className="cs-section-heading">
                        <div>
                            <div className="cs-kicker">
                                <span />
                                THE THINKING BEHIND IT
                            </div>

                            <h2>
                                Better questions.
                                <br />
                                <em>More informed decisions.</em>
                            </h2>
                        </div>

                        <p>
                            CodeSentry is built around a simple idea: useful tooling should
                            make evidence easier to inspect and uncertainty easier to see.
                        </p>
                    </div>

                    <div className="cs-principles">
                        <article className="cs-principle cs-glass">
                            <span className="cs-principle-icon">
                                <FileSearch size={20} aria-hidden="true" />
                            </span>

                            <h3>Evidence over assumptions</h3>

                            <p>
                                Keep the reviewed revision, source context, and check
                                outcomes visible so findings can be evaluated in context.
                            </p>

                            <span className="cs-principle-label">
                                01 — TRACEABILITY
                            </span>
                        </article>

                        <article className="cs-principle cs-glass">
                            <span className="cs-principle-icon">
                                <LockKeyhole size={20} aria-hidden="true" />
                            </span>

                            <h3>People make the call</h3>

                            <p>
                                AI output is a suggestion, not a guarantee. Human reviewers
                                decide whether an issue or proposed fix is useful.
                            </p>

                            <span className="cs-principle-label">
                                02 — HUMAN OVERSIGHT
                            </span>
                        </article>

                        <article className="cs-principle cs-glass">
                            <span className="cs-principle-icon">
                                <Layers size={20} aria-hidden="true" />
                            </span>

                            <h3>Clarity about limitations</h3>

                            <p>
                                Review scope, configured checks, provider availability, and
                                simulated runs all matter when interpreting a result.
                            </p>

                            <span className="cs-principle-label">
                                03 — TRANSPARENCY
                            </span>
                        </article>
                    </div>

                    <div className="cs-research-links">
                        <span>FURTHER READING</span>

                        <a
                            href="https://www.nist.gov/itl/ai-risk-management-framework"
                            target="_blank"
                            rel="noreferrer"
                        >
                            NIST AI Risk Management Framework
                            <ArrowUpRight size={14} aria-hidden="true" />
                        </a>

                        <a
                            href="https://owasp.org/www-project-top-ten/"
                            target="_blank"
                            rel="noreferrer"
                        >
                            OWASP Top 10
                            <ArrowUpRight size={14} aria-hidden="true" />
                        </a>
                    </div>
                </section>

                <section id="faq" className="cs-section cs-faq-section">
                    <div className="cs-wrap cs-faq-layout">
                        <div>
                            <div className="cs-kicker">
                                <span />
                                GOOD TO KNOW
                            </div>

                            <h2>
                                Questions,
                                <br />
                                <em>answered.</em>
                            </h2>

                            <p className="cs-section-lead">
                                A little more about what CodeSentry does today and how to use
                                its results thoughtfully.
                            </p>
                        </div>

                        <div className="cs-faq-list">
                            {faqs.map((item) => (
                                <details className="cs-faq" key={item.question}>
                                    <summary>
                                        {item.question}
                                        <ChevronDown size={18} aria-hidden="true" />
                                    </summary>

                                    <p>{item.answer}</p>
                                </details>
                            ))}
                        </div>
                    </div>
                </section>

                <section className="cs-wrap cs-last-section">
                    <div className="cs-cta">
                        <div className="cs-cta-glow" aria-hidden="true" />

                        <div className="cs-cta-icon">
                            <Sparkles size={21} aria-hidden="true" />
                        </div>

                        <p className="cs-cta-kicker">
                            A MORE THOUGHTFUL WORKFLOW
                        </p>

                        <h2>Ready to look closer?</h2>

                        <p>
                            Open the workspace and start exploring your pull requests.
                        </p>

                        <Link to="/dashboard" className="cs-btn cs-btn-primary">
                            Open CodeSentry
                            <ArrowRight size={17} aria-hidden="true" />
                        </Link>
                    </div>
                </section>
            </main>

            <footer className="cs-footer">
                <div className="cs-wrap cs-footer-inner">
                    <div>
                        <Brand />

                        <p>
                            An AI-assisted code review workspace, built for human judgment.
                        </p>
                    </div>

                    <div className="cs-footer-links">
                        <a href="#features">Features</a>
                        <a href="#faq">FAQ</a>

                        <a
                            href="https://github.com/Mohd-riyaz/Code-Sentry"
                            target="_blank"
                            rel="noreferrer"
                        >
                            GitHub
                            <ArrowUpRight size={13} aria-hidden="true" />
                        </a>
                    </div>

                    <span className="cs-footer-note">
                        UNDER DEVELOPMENT · BUILT WITH CARE
                    </span>
                </div>
            </footer>
        </div>
    )
}