from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
SOURCE_MD = WORKSPACE / "computer_communications_uav_relay_caching_paper_draft.md"
TEMPLATE_DIR = ROOT / "template" / "els-cas-templates"
MAIN_TEX = ROOT / "main.tex"
BODY_TEX = ROOT / "manuscript_body.tex"


def die(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def run_pandoc(markdown: str, shift_heading: bool = False) -> str:
    cmd = [
        "pandoc",
        "--from",
        "markdown+tex_math_dollars+tex_math_single_backslash",
        "--to",
        "latex",
        "--wrap=none",
    ]
    if shift_heading:
        cmd.append("--shift-heading-level-by=-1")
    proc = subprocess.run(
        cmd,
        input=markdown,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        die(proc.stderr.strip() or "pandoc failed")
    return proc.stdout.strip()


def latex_inline(text: str) -> str:
    return run_pandoc(text).replace("\n", " ").strip()


def convert_longtables_for_double_column(latex: str) -> str:
    def replace_table(match: re.Match) -> str:
        rows = []
        for line in match.group(1).splitlines():
            stripped = line.strip()
            if stripped in {r"\endhead", r"\endlastfoot"}:
                continue
            if stripped.startswith(r"\bottomrule"):
                continue
            rows.append(
                line.replace(r"\toprule\noalign{}", r"\toprule")
                .replace(r"\midrule\noalign{}", r"\midrule")
            )

        table_body = "\n".join(rows).strip()
        return (
            "\\begin{table*}[t]\n"
            "\\centering\n"
            "\\caption{Simulation parameter settings.}\n"
            "\\label{tab:simulation-parameters}\n"
            "\\begin{tabular}{@{}ll@{}}\n"
            f"{table_body}\n"
            "\\bottomrule\n"
            "\\end{tabular}\n"
            "\\end{table*}"
        )

    return re.sub(
        r"\\begin\{longtable\}\[\]\{@\{\}ll@\{\}\}\n(.*?)\\end\{longtable\}",
        replace_table,
        latex,
        flags=re.DOTALL,
    )


def format_double_column_equations(latex: str) -> str:
    objective = r"""\[
\max \sum_{t}\sum_{n}\rho_{n,t}s_{n,t}
-\lambda_1\sum_t\sum_n \tau_{n,t}^{total}
-\lambda_2\sum_t E_u(t)
-\lambda_3\sum_t C_u^{cache}(t)
-\lambda_4\sum_t C_u^{rel}(t).
\]"""
    objective_split = r"""\begin{equation}
\begin{aligned}
\max \quad
& \sum_{t}\sum_{n}\rho_{n,t}s_{n,t}
- \lambda_1\sum_t\sum_n \tau_{n,t}^{total} \\
& - \lambda_2\sum_t E_u(t)
- \lambda_3\sum_t C_u^{cache}(t)
- \lambda_4\sum_t C_u^{rel}(t).
\end{aligned}
\end{equation}"""
    return latex.replace(objective, objective_split)


def merge_system_and_problem_sections(latex: str) -> str:
    latex = latex.replace(
        "The remainder of this paper is organized as follows. Section 2 reviews related work. "
        "Section 3 presents the system model. Section 4 formulates the scheduling problem. "
        "Section 5 introduces the proposed algorithm. Section 6 describes the simulation setup "
        "and evaluation metrics. Section 7 discusses expected experimental analysis. "
        "Section 8 concludes the paper.",
        "The remainder of this paper is organized as follows. Section 2 reviews related work. "
        "Section 3 presents the system model and problem formulation. Section 4 introduces "
        "the proposed algorithm. Section 5 describes the simulation setup and evaluation "
        "metrics. Section 6 discusses expected experimental analysis. Section 7 concludes "
        "the paper.",
    )
    latex = latex.replace(
        r"\section{System Model}\label{system-model}",
        r"\section{System Model and Problem Formulation}\label{system-model-and-problem-formulation}",
    )
    start = latex.find(r"\section{Problem Formulation}\label{problem-formulation}")
    end = latex.find(
        r"\section{Proposed Intermittent-Connectivity-Aware Scheduling Framework}",
        start,
    )
    if start == -1 or end == -1:
        return latex

    problem_block = latex[start:end]
    problem_block = problem_block.replace(
        r"\section{Problem Formulation}\label{problem-formulation}",
        r"\subsection{Problem Formulation}\label{problem-formulation}",
        1,
    )
    problem_block = re.sub(r"\\subsection\{", r"\\subsubsection{", problem_block)
    problem_block = problem_block.replace(
        r"\subsubsection{Problem Formulation}\label{problem-formulation}",
        r"\subsection{Problem Formulation}\label{problem-formulation}",
        1,
    )
    return latex[:start] + problem_block + latex[end:]


def rewrite_system_problem_section(latex: str) -> str:
    start_marker = r"\section{System Model and Problem Formulation}\label{system-model-and-problem-formulation}"
    end_marker = r"\section{Proposed Intermittent-Connectivity-Aware Scheduling Framework}"
    start = latex.find(start_marker)
    end = latex.find(end_marker, start)
    if start == -1 or end == -1:
        return latex

    rewritten = r"""\section{System Model and Problem Formulation}\label{system-model-and-problem-formulation}

This section develops an implementation-ready model for intermittent-connectivity-aware task scheduling. For each newly generated industrial task, the scheduler determines whether it should use a direct gateway path, UAV relay, UAV-assisted caching, local execution, or be dropped. Communication reachability, cache availability, computation workload, deadline feasibility, and UAV energy are therefore modeled as coupled parts of the same decision process.

\subsection{Network and Task State}\label{network-and-task-state}

We consider an industrial communication network with a set of terminals \(\mathcal{N}=\{1,2,\ldots,N\}\), a set of edge gateways \(\mathcal{G}=\{1,2,\ldots,G\}\), and one UAV. The notation can be extended to multiple UAVs by using the UAV index \(u\). Time is divided into slots \(t\in\{1,2,\ldots,T\}\) with slot duration \(\Delta t\). At the beginning of each slot, the scheduler observes terminal positions, gateway workloads, direct and UAV-assisted link states, the UAV position, the UAV residual energy, and the UAV cache occupancy.

A task generated by terminal \(n\) at slot \(t\) is represented as
\[
\mathcal{K}_{n,t}=\{D_{n,t}, C_{n,t}, T_{n,t}, \rho_{n,t}, \phi_{n,t}\},
\]
where \(D_{n,t}\) is the input data size, \(C_{n,t}\) is the required CPU cycles, \(T_{n,t}\) is the deadline, \(\rho_{n,t}\) is the task priority, and \(\phi_{n,t}\) is the task type. This representation keeps the model independent of a specific industrial application while still capturing the properties that determine whether a sensing, inspection, monitoring, or synchronization task can be completed before its deadline.

\subsection{Connectivity-Aware Service Modes}\label{connectivity-aware-service-modes}

The key difference from conventional offloading models is that an offloading option is valid only when a feasible communication path exists. For any transmitter--receiver pair \((i,j)\), the achievable rate used in the simulation is
\begin{equation}
R_{i,j}(t)=B_{i,j}\log_2\left(1+\frac{P_i h_{i,j}(t)}{N_0B_{i,j}}\right),
\end{equation}
where \(B_{i,j}\) is the link bandwidth, \(P_i\) is the transmit power, \(N_0\) is the noise power spectral density, and \(h_{i,j}(t)\) is the channel gain. A simple blockage-aware channel gain is
\begin{equation}
h_{i,j}(t)=\beta_0 d_{i,j}(t)^{-\alpha_{\ell_{i,j}(t)}}\chi_{\ell_{i,j}(t)},
\end{equation}
where \(d_{i,j}(t)\) is the Euclidean distance, \(\beta_0\) is the reference gain, \(\ell_{i,j}(t)\in\{\mathrm{LoS},\mathrm{NLoS}\}\) is the link state, \(\alpha_{\ell}\) is the path-loss exponent, and \(\chi_{\ell}\) is an additional attenuation factor. In the simulation, \(\ell_{i,j}(t)\) is generated by geometry-based blockage and then updated by a two-state Markov process with transition probabilities \(p_{\mathrm{LB}}\) and \(p_{\mathrm{BL}}\).

For a terminal--gateway pair \((n,g)\), the direct-link availability is denoted by
\[
a_{n,g}(t)\in\{0,1\},
\]
where \(a_{n,g}(t)=1\) means that terminal \(n\) can directly reach gateway \(g\) at slot \(t\). A general reachability model is
\[
a_{n,g}(t)=\mathbb{I}\left(\mathrm{LoS}_{n,g}(t)=1,\ R_{n,g}(t)\geq R^{\min}\right),
\]
where \(R^{\min}\) is the minimum transmission rate required for stable offloading.

When no direct gateway path is usable, the UAV may provide an assisted path. The relay feasibility between terminal \(n\), UAV \(u\), and gateway \(g\) is
\[
b_{n,u,g}(t)=\mathbb{I}\left(R_{n,u}(t)\geq R^{\min},\ R_{u,g}(t)\geq R^{\min}\right).
\]
Thus, direct offloading depends on \(a_{n,g}(t)\), relay offloading depends on \(b_{n,u,g}(t)\), and UAV caching is considered when the terminal can upload the task to the UAV but immediate forwarding to a gateway is not deadline-feasible. The UAV cache state is
\[
S_u(t)=\sum_{k\in\mathcal{Q}_u(t)}D_k,
\]
where \(\mathcal{Q}_u(t)\) is the set of tasks currently cached at the UAV. Cache admission is allowed only if
\[
S_u(t)+\sum_n x_{n,u,t}^{cache}D_{n,t}\leq S_u^{\max},
\]
where \(x_{n,u,t}^{cache}\) indicates whether task \(\mathcal{K}_{n,t}\) is admitted into the UAV cache and \(S_u^{\max}\) is the cache capacity. Cached tasks are stored in earliest-deadline-first order, with priority \(\rho_{n,t}\) used to break ties. A cached task is forwarded in a later slot \(t'\) only if the UAV--gateway path becomes available and the remaining deadline is sufficient for forwarding, gateway queueing, and computation.

\subsection{Delay, Resource, and Energy Accounting}\label{delay-resource-and-energy-accounting}

For gateway execution, the computation time of task \(\mathcal{K}_{n,t}\) at gateway \(g\) is
\[
\tau_{n,g,t}^{cmp}=\frac{C_{n,t}}{f_{n,g,t}},
\]
where \(f_{n,g,t}\) is the CPU resource allocated by gateway \(g\). Gateway resources satisfy
\[
\sum_n f_{n,g,t}\leq F_g^{\max},\quad \forall g,t,
\]
and \(q_{g,t}\) denotes the gateway queueing delay. In the simulation, each gateway serves accepted tasks in earliest-deadline-first order. For online delay estimation, the CPU share of a candidate task is approximated by
\begin{equation}
\hat f_{n,g,t}=\frac{F_g^{\max}}{Q_g(t)+1},
\end{equation}
where \(Q_g(t)\) is the number of tasks already queued at gateway \(g\).

The end-to-end delay depends on the selected service mode. Direct offloading, UAV relay, and UAV caching have delays
\begin{align}
\tau_{n,g,t}^{dir}
&=\frac{D_{n,t}}{R_{n,g}(t)}+q_{g,t}+\frac{C_{n,t}}{f_{n,g,t}},\\
\tau_{n,u,g,t}^{rel}
&=\frac{D_{n,t}}{R_{n,u}(t)}
+\frac{D_{n,t}}{R_{u,g}(t)}
+q_{g,t}+\frac{C_{n,t}}{f_{n,g,t}},\\
\tau_{n,u,g,t}^{cache}
&=\frac{D_{n,t}}{R_{n,u}(t)}
+w_{u,g}(t)
+\frac{D_{n,t}}{R_{u,g}(t')}
+q_{g,t'}\\
&\quad +\frac{C_{n,t}}{f_{n,g,t'}},
\end{align}
where \(w_{u,g}(t)\) is the waiting time before a feasible UAV--gateway forwarding opportunity appears. Local execution is computed as
\begin{equation}
\tau_{n,t}^{loc}=\frac{C_{n,t}}{f_n^{loc}},
\end{equation}
where \(f_n^{loc}\) is the local CPU frequency of terminal \(n\). For a given decision, the total delay \(\tau_{n,t}^{total}\) is the delay of the selected mode.

The UAV energy budget couples communication assistance with mobility and storage:
\begin{equation}
E_u(t)=e_u^{fly}\|\mathbf{p}_u(t+1)-\mathbf{p}_u(t)\|
+P_u^{tx}T_u^{tx}(t)+e_u^{store}S_u(t)\Delta t,
\end{equation}
where \(e_u^{fly}\) is the movement energy coefficient, \(\mathbf{p}_u(t)\) is the UAV position, \(P_u^{tx}\) is the UAV transmit power, \(T_u^{tx}(t)\) is the UAV forwarding airtime, and \(e_u^{store}\) is the cache storage energy coefficient. The residual energy satisfies
\[
E_u^{remain}(t)\geq E_u^{min},\quad \forall u,t.
\]
This constraint prevents the scheduler from improving short-term task completion by exhausting the UAV below its required reserve energy. The relay and cache costs in the objective are defined as normalized overhead terms:
\begin{align}
C_u^{rel}(t)
&=\sum_{n,g}x_{n,u,g,t}^{rel}
\left(\frac{D_{n,t}}{R_{n,u}(t)}+\frac{D_{n,t}}{R_{u,g}(t)}\right),\\
C_u^{cache}(t)
&=\frac{S_u(t)}{S_u^{\max}}.
\end{align}

\subsection{Reliable Scheduling Problem}\label{reliable-scheduling-problem}

For each task, the scheduler selects one of five mutually exclusive actions: local execution, direct offloading, UAV relay offloading, UAV caching, or dropping. The binary variables are
\[
x_{n,t}^{loc},\quad x_{n,g,t}^{dir},\quad
x_{n,u,g,t}^{rel},\quad x_{n,u,t}^{cache},\quad
x_{n,t}^{drop}\in\{0,1\}.
\]
Each task must be assigned to exactly one mode:
\begin{equation}
\begin{aligned}
x_{n,t}^{loc}+x_{n,t}^{drop}
+\sum_g x_{n,g,t}^{dir}
+\sum_{u,g}x_{n,u,g,t}^{rel}
+\sum_u x_{n,u,t}^{cache}
=1.
\end{aligned}
\end{equation}

A task is successful only if the selected mode completes before the deadline:
\[
s_{n,t}=\mathbb{I}\left(\tau_{n,t}^{total}\leq T_{n,t}\right).
\]
The objective is to maximize priority-weighted task completion while penalizing delay and UAV assistance cost:
\begin{equation}
\begin{aligned}
\max \quad
& \sum_t\sum_n \rho_{n,t}s_{n,t}
-\lambda_1\sum_t\sum_n \tau_{n,t}^{total} \\
&-\lambda_2\sum_t E_u(t)
-\lambda_3\sum_t C_u^{cache}(t)
-\lambda_4\sum_t C_u^{rel}(t).
\end{aligned}
\end{equation}
The main feasibility constraints are
\begin{align}
x_{n,g,t}^{dir} &\leq a_{n,g}(t),\\
x_{n,u,g,t}^{rel} &\leq b_{n,u,g}(t),\\
\tau_{n,t}^{total} &\leq T_{n,t}\quad \text{if }s_{n,t}=1,\\
\sum_n f_{n,g,t} &\leq F_g^{\max},\quad \forall g,t,\\
S_u(t)+\sum_n x_{n,u,t}^{cache}D_{n,t} &\leq S_u^{\max},\quad \forall u,t,\\
E_u^{remain}(t) &\geq E_u^{min},\quad \forall u,t.
\end{align}

The resulting problem is a mixed-integer scheduling problem with coupled path reachability, gateway workload, cache capacity, task-deadline, and UAV-energy constraints. Solving it exactly at every slot is computationally expensive, which motivates the structured online scheduling framework developed in the next section.

"""
    return latex[:start] + rewritten + latex[end:]


def complete_experiment_specifications(latex: str) -> str:
    latex = latex.replace(
        "Terminals with higher \\(\\Gamma_{n,t}\\) are more likely to benefit from UAV assistance.",
        r"""Terminals with higher \(\Gamma_{n,t}\) are more likely to benefit from UAV assistance.

\subsection{UAV Mobility and Cache Forwarding Rules}\label{uav-mobility-and-cache-forwarding-rules}

At each slot, the UAV selects the top \(M\) high-risk terminals whose direct gateway links are unavailable and whose task queues are nonempty. The UAV target position is the risk-weighted centroid
\begin{equation}
\mathbf{p}_u^{tar}(t)=
\frac{\sum_{n\in\mathcal{H}(t)}\Gamma_{n,t}\mathbf{p}_n(t)}
{\sum_{n\in\mathcal{H}(t)}\Gamma_{n,t}},
\end{equation}
where \(\mathcal{H}(t)\) is the selected high-risk terminal set. The UAV position is updated by
\begin{equation}
\mathbf{p}_u(t+1)=\mathbf{p}_u(t)+
\min\left(v_u^{\max}\Delta t,d_u^{tar}(t)\right)
\frac{\mathbf{p}_u^{tar}(t)-\mathbf{p}_u(t)}{d_u^{tar}(t)},
\end{equation}
where \(d_u^{tar}(t)=\|\mathbf{p}_u^{tar}(t)-\mathbf{p}_u(t)\|\). If \(\mathcal{H}(t)\) is empty or \(d_u^{tar}(t)=0\), the UAV keeps its current position.

Cached tasks are processed before new cache admissions. The cache queue is ordered by earliest deadline first, with task priority used to break ties. A cached task \(k\) is forwarded to the gateway \(g\) with the smallest estimated completion delay if \(R_{u,g}(t)\geq R^{\min}\) and
\begin{equation}
T_k^{remain}(t)\geq
\frac{D_k}{R_{u,g}(t)}+q_{g,t}+\frac{C_k}{\hat f_{k,g,t}}.
\end{equation}
Otherwise, the task remains in the cache until a feasible forwarding opportunity appears or the deadline expires. For new cache admission, the scheduler uses the same test after adding the terminal--UAV upload time \(D_{n,t}/R_{n,u}(t)\)."""
    )

    latex = latex.replace(
        r"  \textbf{UAV caching:} If immediate forwarding is infeasible but the task has sufficient slack time and UAV cache is available, the task is cached at the UAV for delayed forwarding.",
        r"  \textbf{UAV caching:} If immediate forwarding is infeasible, the terminal--UAV link is available, the cache has enough residual capacity, and the estimated remaining slack can cover future forwarding and computation, the task is cached at the UAV.",
    )
    latex = latex.replace(
        r"  \textbf{Task dropping or degradation:} If all options fail, the task is dropped or degraded.",
        r"  \textbf{Task dropping:} If all options fail, the task is dropped and counted as an unsuccessful task.",
    )
    latex = latex.replace(
        r"  Select high-risk terminals or areas for UAV assistance.",
        r"  Select the top \(M\) high-risk disconnected terminals and update the UAV target position.",
    )
    latex = latex.replace(
        r"  Collect newly arrived tasks.",
        r"  Forward feasible cached tasks in earliest-deadline-first order, and remove expired cached tasks.",
    )
    latex = latex.replace(
        r"  For each task, compute task urgency score \(\Pi_{n,t}\).",
        r"  Collect newly arrived tasks and compute task urgency score \(\Pi_{n,t}\).",
    )
    latex = latex.replace(
        r"  Else if UAV cache is available and the task has sufficient slack time, cache the task at UAV.",
        r"  Else if the terminal--UAV link is available, cache capacity is sufficient, and the slack test passes, cache the task at UAV.",
    )
    latex = latex.replace(
        r"  Else drop or degrade the task.",
        r"  Else drop the task.",
    )

    latex = latex.replace(
        r"  \textbf{UAV Cache Only:} UAV supports caching but not relay forwarding.",
        r"  \textbf{UAV Cache Only:} The UAV may store terminal uploads and forward cached tasks in later slots, but same-slot relay forwarding is disabled.",
    )

    old_table = r"""\begin{table*}[t]
\centering
\caption{Simulation parameter settings.}
\label{tab:simulation-parameters}
\begin{tabular}{@{}ll@{}}
\toprule
Parameter & Value \\
\midrule
Industrial area & \(200\times 100\,m^2\) \\
Number of terminals & 20--80 \\
Number of gateways & 3--5 \\
Number of UAVs & 1 \\
Task data size & 5--50 MB \\
Task deadline & 0.2--2 s \\
UAV cache capacity & 100--500 MB \\
Gateway CPU capacity & scenario-dependent \\
Link state model & geometry blockage + Markov transition \\
\bottomrule
\end{tabular}
\end{table*}"""
    new_table = r"""\begin{table*}[t]
\centering
\caption{Default simulation parameter settings.}
\label{tab:simulation-parameters}
\begin{tabular}{@{}ll@{}}
\toprule
Parameter & Default value or range \\
\midrule
Industrial area & \(200\times 100\,m^2\) \\
Slot duration & \(\Delta t=0.1\,s\) \\
Number of terminals & 20--80 \\
Number of gateways & 3--5 \\
Number of UAVs & 1 \\
UAV maximum speed & 10--20 m/s \\
UAV target set size & \(M=3\) high-risk terminals \\
Task data size & 5--50 MB \\
Task CPU cycles & 0.5--5 Gcycles \\
Task deadline & 0.2--2 s \\
Terminal local CPU & 0.5--2 GHz \\
Gateway CPU capacity & 20--60 GHz \\
Link bandwidth & 10 MHz per active link \\
Terminal/UAV transmit power & 0.2 W / 1 W \\
Noise spectral density & \(-174\) dBm/Hz \\
Minimum rate \(R^{\min}\) & 1 Mbps \\
LoS/NLoS path-loss exponents & 2.2 / 3.5 \\
NLoS attenuation factor & \(\chi_{\mathrm{NLoS}}=0.1\) \\
UAV cache capacity & 100--500 MB \\
Blockage transition probabilities & \(p_{\mathrm{LB}}=0.05\)--0.30, \(p_{\mathrm{BL}}=0.10\)--0.50 \\
Scoring weights & uniform by default; tuned in sensitivity tests \\
Repeated runs & 20 random seeds per setting \\
\bottomrule
\end{tabular}
\end{table*}"""
    latex = latex.replace(old_table, new_table)
    latex = latex.replace(
        "This section should be completed after simulations are conducted. The expected structure is as follows.",
        "This section will be completed after simulations are conducted. The analysis will report measured results for reliability, delay, energy cost, cache effectiveness, and runtime.",
    )
    latex = latex.replace(
        "This experiment compares different methods under increasing blockage probability. The expected finding is that direct-offloading-only and nearest-gateway methods suffer significant completion degradation as blockage becomes more severe, while the proposed framework maintains higher completion ratio by using UAV relay and cache assistance.",
        "This experiment compares different methods under increasing blockage probability. The analysis will quantify how completion ratio changes as direct terminal--gateway paths become less reliable.",
    )
    latex = latex.replace(
        "This experiment focuses on the proportion of task failures caused by unavailable communication paths. The proposed method should reduce connectivity-induced failures by restoring temporary offloading paths through UAV assistance.",
        "This experiment focuses on the proportion of task failures caused by unavailable communication paths and measures how much relay and cache assistance reduces such failures.",
    )
    latex = latex.replace(
        "This experiment evaluates whether high-priority tasks are better protected. Since the proposed method includes task priority and deadline urgency in the scheduling score, it should achieve higher priority-weighted completion than non-priority-aware baselines.",
        "This experiment evaluates whether high-priority tasks are better protected when priority and deadline urgency are included in the scheduling score.",
    )
    latex = latex.replace(
        "This experiment compares the full method with relay-only, cache-only, and no-risk-scoring variants. The purpose is to show that relay provides immediate path restoration, caching provides delay-tolerant recovery, and risk scoring improves UAV assistance efficiency.",
        "This experiment compares the full method with relay-only, cache-only, and no-risk-scoring variants to isolate the measured contribution of each module.",
    )
    latex = latex.replace(
        "This experiment evaluates scheduling runtime as the number of terminals increases. The proposed method should remain suitable for real-time scheduling due to its structured heuristic design.",
        "This experiment evaluates scheduling runtime as the number of terminals increases and reports whether the measured runtime remains compatible with slot-level scheduling.",
    )
    return latex


def rewrite_scheduling_framework_section(latex: str) -> str:
    start_marker = r"\section{Proposed Intermittent-Connectivity-Aware Scheduling Framework}\label{proposed-intermittent-connectivity-aware-scheduling-framework}"
    end_marker = r"\section{Simulation Setup}\label{simulation-setup}"
    start = latex.find(start_marker)
    end = latex.find(end_marker, start)
    if start == -1 or end == -1:
        return latex

    rewritten = r"""\section{Proposed Intermittent-Connectivity-Aware Scheduling Framework}\label{proposed-intermittent-connectivity-aware-scheduling-framework}

The optimization problem in Section~\ref{system-model-and-problem-formulation} is difficult to solve exactly in every slot because link reachability, gateway queues, cache occupancy, and UAV energy evolve jointly. We therefore develop an online scheduling framework that separates slow connectivity restoration from fast task-level dispatching. At each slot, the framework first updates the UAV assistance target according to connectivity risk, then maintains the UAV cache, and finally schedules newly arrived tasks using deadline-feasibility checks. This design keeps the decision process explicit and directly implementable in simulation.

\subsection{Connectivity-Risk-Aware UAV Assistance}\label{connectivity-risk-aware-uav-assistance}

The UAV should assist terminals for which direct offloading is both unreliable and consequential for task completion. For terminal \(n\), we define the risk score as
\begin{equation}
\Gamma_{n,t}=
\omega_1(1-\bar a_n(t))
+\omega_2\frac{D_{n,t}}{D^{\max}}
+\omega_3\frac{\rho_{n,t}}{\rho^{\max}}
+\omega_4\frac{1}{T_{n,t}^{remain}+\epsilon},
\end{equation}
where \(\bar a_n(t)\) is the recent direct-link availability ratio computed over a sliding window, \(T_{n,t}^{remain}\) is the remaining deadline, and \(\epsilon\) avoids division by zero. The weights \(\omega_i\geq0\) satisfy \(\sum_i\omega_i=1\). A larger \(\Gamma_{n,t}\) indicates that terminal \(n\) is more likely to require UAV assistance.

Let \(\mathcal{H}(t)\) denote the top \(M\) terminals with the largest risk scores among terminals whose direct gateway links are unavailable and whose task queues are nonempty. If \(\mathcal{H}(t)\neq\emptyset\), the UAV target is the risk-weighted centroid
\begin{equation}
\mathbf{p}_u^{tar}(t)=
\frac{\sum_{n\in\mathcal{H}(t)}\Gamma_{n,t}\mathbf{p}_n(t)}
{\sum_{n\in\mathcal{H}(t)}\Gamma_{n,t}} .
\end{equation}
The UAV then moves toward this target under the maximum-speed constraint:
\begin{equation}
\mathbf{p}_u(t+1)=
\mathbf{p}_u(t)+
\delta_u(t)\frac{\mathbf{p}_u^{tar}(t)-\mathbf{p}_u(t)}
{\|\mathbf{p}_u^{tar}(t)-\mathbf{p}_u(t)\|},
\end{equation}
where
\[
\delta_u(t)=
\min\left(v_u^{\max}\Delta t,
\|\mathbf{p}_u^{tar}(t)-\mathbf{p}_u(t)\|\right).
\]
If \(\mathcal{H}(t)=\emptyset\) or the target coincides with the current UAV position, the UAV keeps its current position.

\subsection{Cache Maintenance and Forwarding}\label{cache-maintenance-and-forwarding}

Cache maintenance is performed before new task admission. Expired cached tasks are removed and counted as deadline failures. The remaining cached tasks are sorted by earliest deadline first, with task priority used as a tie-breaker. For a cached task \(k\), the UAV selects the gateway with the smallest estimated completion delay among reachable gateways. Forwarding is allowed only if
\begin{equation}
R_{u,g}(t)\geq R^{\min}
\quad\text{and}\quad
T_k^{remain}(t)\geq
\frac{D_k}{R_{u,g}(t)}+q_{g,t}+\frac{C_k}{\hat f_{k,g,t}} .
\end{equation}
If no gateway satisfies this condition, task \(k\) remains in the cache until a feasible forwarding opportunity appears or its deadline expires. A newly arrived task is admitted into the cache only when the terminal--UAV upload is feasible, the residual cache capacity is sufficient, and the same slack test remains feasible after adding the upload delay \(D_{n,t}/R_{n,u}(t)\).

\subsection{Deadline-Aware Task Dispatching}\label{deadline-aware-task-dispatching}

After cache maintenance, newly arrived tasks are ranked by urgency:
\begin{equation}
\Pi_{n,t}=
\eta_1\rho_{n,t}
+\eta_2\frac{1}{T_{n,t}^{remain}+\epsilon}
+\eta_3(1-\max_g a_{n,g}(t))
+\eta_4\frac{D_{n,t}}{D^{\max}},
\end{equation}
where \(\eta_i\geq0\) and \(\sum_i\eta_i=1\). Tasks with higher priority, tighter deadlines, unavailable direct links, and larger input sizes are processed earlier.

For each task in descending order of \(\Pi_{n,t}\), the scheduler applies the following ordered feasibility checks. First, it selects the reachable gateway with the minimum estimated direct completion delay. If the direct mode satisfies the task deadline, the task is directly offloaded. Second, if direct offloading is infeasible, the scheduler checks UAV relay candidates and selects the feasible relay path with the minimum estimated completion delay. Third, if immediate forwarding is infeasible but terminal--UAV upload and future cache forwarding are slack-feasible, the task is cached at the UAV. Fourth, if local execution meets the deadline, the task is processed locally. Otherwise, the task is dropped and counted as unsuccessful. This ordering prioritizes immediate edge execution when possible and uses the UAV mainly to recover tasks affected by intermittent connectivity.

\begin{algorithm}[t]
\caption{Intermittent-Connectivity-Aware UAV Relay and Caching Scheduling}
\label{alg:relay-cache-scheduling}
\begin{algorithmic}[1]
\Require Terminal set \(\mathcal{N}\), gateway set \(\mathcal{G}\), UAV state, task queues, link states
\Ensure Scheduling decisions and task completion states
\For{each slot \(t\)}
  \State Update direct links \(a_{n,g}(t)\), relay links \(b_{n,u,g}(t)\), queues, cache state, and UAV energy
  \For{each terminal \(n\)}
    \State Compute connectivity risk \(\Gamma_{n,t}\)
  \EndFor
  \State Select \(\mathcal{H}(t)\) and update UAV position
  \State Remove expired cached tasks
  \State Forward feasible cached tasks using EDF order
  \State Collect newly arrived tasks
  \For{each new task}
    \State Compute urgency score \(\Pi_{n,t}\)
  \EndFor
  \State Sort new tasks by descending \(\Pi_{n,t}\)
  \For{each task in the sorted list}
    \If{a direct gateway is deadline-feasible}
      \State Assign the task to the best direct gateway
    \ElsIf{a UAV relay path is deadline-feasible}
      \State Relay the task through the UAV
    \ElsIf{UAV cache admission is capacity- and slack-feasible}
      \State Cache the task at the UAV
    \ElsIf{local execution is deadline-feasible}
      \State Execute the task locally
    \Else
      \State Drop the task
    \EndIf
    \State Update gateway queue, UAV cache, UAV energy, and task state
  \EndFor
\EndFor
\end{algorithmic}
\end{algorithm}

\subsection{Complexity Analysis}\label{complexity-analysis}

In each slot, link updates cost \(O(NG)\). Risk and urgency scoring cost \(O(N)\), and task ordering costs \(O(N\log N)\). Each task checks at most \(G\) direct gateway candidates and \(UG\) UAV relay candidates. The per-slot complexity is
\begin{equation}
O\!\left(NG+N\log N+N(G+UG)\right).
\end{equation}
For the single-UAV case considered in the basic setting, the complexity becomes \(O(NG+N\log N)\), which is suitable for slot-level simulation and online heuristic scheduling.

"""
    return latex[:start] + rewritten + latex[end:]


def clean_body(markdown: str) -> str:
    lines = []
    for line in markdown.splitlines():
        if re.match(r"^\s*---\s*$", line):
            continue
        line = re.sub(r"^(#{2,6})\s+\d+(?:\.\d+)*\.?\s+", r"\1 ", line)
        lines.append(line)
    return "\n".join(lines).strip() + "\n"


def extract_sections(markdown: str) -> dict:
    title_match = re.search(r"^#\s+(.+?)\s*$", markdown, flags=re.MULTILINE)
    if not title_match:
        die("No Markdown title found.")

    abstract_match = re.search(
        r"##\s+Abstract\s*(.*?)\n\*\*Keywords:\*\*\s*(.*?)\s*\n",
        markdown,
        flags=re.DOTALL,
    )
    if not abstract_match:
        die("No abstract/keywords block found.")

    intro = markdown.find("## 1. Introduction")
    notes = markdown.find("## Notes for Completion Before Submission")
    if intro < 0:
        die("No Introduction section found.")
    if notes < 0:
        notes = len(markdown)

    return {
        "title": title_match.group(1).strip(),
        "abstract": abstract_match.group(1).strip(),
        "keywords": abstract_match.group(2).strip(),
        "body": clean_body(markdown[intro:notes]),
    }


def copy_template_files() -> None:
    if not TEMPLATE_DIR.exists():
        die(f"Template directory not found: {TEMPLATE_DIR}")
    for name in ["cas-sc.cls", "cas-dc.cls", "cas-common.sty", "cas-model2-names.bst"]:
        shutil.copy2(TEMPLATE_DIR / name, ROOT / name)
    refs = ROOT / "references.bib"
    if not refs.exists():
        refs.write_text(
            "% Add BibTeX entries here, then uncomment the bibliography lines in main.tex.\n",
            encoding="utf-8",
        )


def build_main_tex(parts: dict, body_latex: str) -> str:
    title = latex_inline(parts["title"])
    abstract = run_pandoc(parts["abstract"])
    keywords = [
        latex_inline(k.strip())
        for k in parts["keywords"].rstrip(".").split(";")
        if k.strip()
    ]
    keyword_tex = r" \sep ".join(keywords)

    return rf"""%%
%% Computer Communications manuscript generated from Markdown.
%% Official Elsevier CAS template source:
%% https://www.sciencedirect.com/journal/computer-communications/publish/guide-for-authors
%%
\documentclass[a4paper,fleqn]{{cas-dc}}
%% Double-column Elsevier CAS template.

\usepackage[numbers,sort&compress]{{natbib}}
\usepackage{{amsmath,amssymb}}
\usepackage{{booktabs,array}}
\usepackage{{algorithm}}
\usepackage{{algpseudocode}}
\usepackage{{url}}

\providecommand{{\tightlist}}{{%
  \setlength{{\itemsep}}{{0pt}}\setlength{{\parskip}}{{0pt}}}}

\begin{{document}}
\let\WriteBookmarks\relax
\def\floatpagepagefraction{{1}}
\def\textpagefraction{{.001}}

\shorttitle{{UAV Relay and Caching for Reliable Edge Scheduling}}
\shortauthors{{Author et al.}}

\title [mode = title]{{{title}}}

%% TODO: Replace placeholder author and affiliation information before submission.
\author[1]{{Author Name}}
\cormark[1]
\ead{{author@example.com}}

\affiliation[1]{{organization={{Institution Name}},
            addressline={{Department or School}},
            city={{City}},
            postcode={{Postcode}},
            country={{Country}}}}

\cortext[1]{{Corresponding author}}

\begin{{abstract}}
{abstract}
\end{{abstract}}

\begin{{highlights}}
\item Models intermittent terminal-gateway reachability in edge scheduling.
\item Uses a UAV as relay and temporary cache for blocked links.
\item Designs deadline-aware scheduling for direct, relay, cache, and local modes.
\end{{highlights}}

\begin{{keywords}}
{keyword_tex}
\end{{keywords}}

\maketitle

{body_latex}

%% TODO: Add real BibTeX entries and citations before submission.
%% Computer Communications requests numbered references in square brackets.
%% \bibliographystyle{{cas-model2-names}}
%% \bibliography{{references}}

%% TODO: If generative AI tools were used in manuscript preparation,
%% add Elsevier's required declaration section before the references.

\end{{document}}
"""


def main() -> None:
    copy_template_files()
    markdown = SOURCE_MD.read_text(encoding="utf-8")
    parts = extract_sections(markdown)
    body_latex = run_pandoc(parts["body"], shift_heading=True)
    body_latex = convert_longtables_for_double_column(body_latex)
    body_latex = format_double_column_equations(body_latex)
    body_latex = merge_system_and_problem_sections(body_latex)
    body_latex = rewrite_system_problem_section(body_latex)
    body_latex = complete_experiment_specifications(body_latex)
    body_latex = rewrite_scheduling_framework_section(body_latex)
    BODY_TEX.write_text(body_latex + "\n", encoding="utf-8")
    MAIN_TEX.write_text(build_main_tex(parts, body_latex), encoding="utf-8")
    print(f"Wrote {MAIN_TEX}")
    print(f"Wrote {BODY_TEX}")


if __name__ == "__main__":
    main()
