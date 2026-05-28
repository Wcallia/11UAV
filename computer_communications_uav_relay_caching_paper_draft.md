# Intermittent-Connectivity-Aware UAV Relay and Caching for Reliable Edge Task Scheduling in Industrial Communication Networks

## Abstract

Reliable task execution in industrial communication networks increasingly depends on edge-assisted data processing, where industrial terminals continuously generate latency-sensitive sensing, inspection, and monitoring tasks. Most existing edge task offloading studies assume that terminal-to-gateway links are continuously available, or model link dynamics only as time-varying transmission rates. However, in practical industrial environments with metallic structures, moving equipment, and temporary obstacles, direct terminal-gateway links may become intermittently unavailable, causing task failures before computation starts. To address this issue, this paper investigates an intermittent-connectivity-aware UAV-assisted edge task scheduling problem. A UAV is introduced as a mobile relay and temporary cache to restore offloading paths when direct links are blocked. We formulate a deadline-constrained task scheduling problem that jointly considers link reachability, task urgency, gateway workload, UAV relay feasibility, cache capacity, and energy cost. To support real-time scheduling, we propose a structured relay-and-cache-assisted scheduling framework. The framework first evaluates connectivity interruption risks and selects high-risk terminals for UAV assistance, and then performs deadline-aware decisions among direct offloading, UAV relay offloading, UAV caching, local execution, and task dropping. Simulation experiments are designed to evaluate task completion ratio, high-priority task reliability, connectivity-induced failure ratio, average delay, UAV energy cost, and scheduling runtime under different blockage intensities and system loads.

**Keywords:** Industrial communication networks; UAV relay; edge task scheduling; intermittent connectivity; UAV caching; reliable offloading; mobile edge computing.

---

## 1. Introduction

Industrial communication networks are evolving toward edge-assisted intelligent systems, where sensing terminals, mobile platforms, robotic devices, and edge gateways collaborate to support real-time monitoring, visual inspection, quality analysis, and process-state synchronization. By deploying edge gateways close to industrial terminals, computation-intensive tasks can be processed with lower latency than cloud-only solutions. This paradigm is particularly important for industrial scenarios where task results must be returned within strict deadlines.

A common assumption in existing edge offloading and collaborative scheduling studies is that terminal-to-edge links are available when offloading decisions are made. Link dynamics are usually represented by time-varying data rates, signal-to-noise ratios, or channel gains. Under this assumption, the scheduler mainly determines whether a task should be executed locally or offloaded to a suitable edge gateway. However, this assumption can be overly optimistic in industrial communication networks. Metallic structures, large equipment, mobile platforms, and temporary obstacles can cause intermittent blockage between terminals and gateways. In such cases, the main bottleneck is not only limited computing resources or low transmission rates, but also the temporary absence of a feasible offloading path.

This observation motivates a different scheduling perspective. When terminal-gateway connectivity is intermittent, task execution may fail before computation starts. Therefore, communication reachability should be treated as an explicit scheduling constraint rather than a background channel parameter. In addition to optimizing delay, workload, and energy consumption, the scheduler must determine whether a feasible direct or assisted communication path can be established before the task deadline.

Unmanned aerial vehicles (UAVs) provide a flexible way to support temporary connectivity restoration. Compared with fixed relays, a UAV can reposition itself according to time-varying blockage and task distributions. In this paper, the UAV is not considered as a replacement for ground edge gateways. Instead, it serves as a mobile relay and temporary cache. When direct terminal-gateway links are unavailable, a UAV may relay task data from terminals to gateways. When immediate forwarding is infeasible but the task still has remaining slack time, the UAV may temporarily cache the task and forward it once a feasible path becomes available.

However, directly optimizing UAV assistance, task offloading, caching, gateway assignment, and deadline satisfaction leads to a coupled mixed-integer scheduling problem. Such a monolithic formulation is difficult to solve online, especially when industrial tasks arrive dynamically and link states change rapidly. To address this challenge, we propose an intermittent-connectivity-aware UAV relay and caching framework for reliable edge task scheduling. The framework follows a structured design: a connectivity-risk evaluation module identifies terminals that are likely to suffer from link interruption, while a deadline-aware scheduling module determines whether each task should be directly offloaded, relayed through the UAV, cached at the UAV, locally executed, or dropped.

The main contributions of this paper are summarized as follows:

1. We identify intermittent terminal-gateway connectivity as a critical source of task failure in industrial communication networks and explicitly model link reachability as a task scheduling constraint.

2. We introduce a UAV relay-and-cache-assisted connectivity restoration mechanism, where the UAV supports task forwarding and temporary storage when direct offloading paths are unavailable.

3. We formulate a deadline-constrained reliable edge task scheduling problem that jointly considers task priority, link availability, gateway workload, UAV relay feasibility, cache capacity, and energy cost.

4. We propose a structured real-time scheduling framework that decouples connectivity-risk-aware UAV assistance from fast task-level offloading, relay, caching, and local execution decisions.

5. We design a simulation methodology to evaluate the proposed framework under different blockage intensities, terminal densities, UAV cache capacities, and task deadline requirements.

The remainder of this paper is organized as follows. Section 2 reviews related work. Section 3 presents the system model. Section 4 formulates the scheduling problem. Section 5 introduces the proposed algorithm. Section 6 describes the simulation setup and evaluation metrics. Section 7 discusses expected experimental analysis. Section 8 concludes the paper.

---

## 2. Related Work

### 2.1 Edge Task Offloading in Industrial Communication Networks

Edge task offloading has been widely studied to support latency-sensitive industrial applications. Existing studies typically optimize local execution, edge offloading, computation resource allocation, and workload balancing under communication and computation constraints. These works provide effective methods for reducing task delay and energy consumption. Nevertheless, many of them assume that a terminal can access an edge gateway whenever offloading is selected. Even when wireless channel variations are considered, the link is usually modeled as a rate-varying channel rather than an intermittently unavailable path. This paper focuses on the latter case, where the absence of a feasible offloading path may directly cause deadline violations.

### 2.2 UAV-Assisted Communication and Edge Computing

UAVs have been used as aerial base stations, mobile relays, data collectors, and edge computing nodes. Existing UAV-assisted edge computing studies often exploit UAV mobility to improve coverage, reduce transmission distance, and provide additional computing resources. Some works jointly optimize UAV trajectories, task offloading, and resource allocation. However, in industrial communication networks, UAVs may be more suitable as auxiliary relay/cache nodes rather than unrestricted flying edge servers. This paper therefore emphasizes UAV-assisted connectivity restoration under intermittent terminal-gateway links.

### 2.3 Reliable Scheduling under Intermittent Connectivity

Intermittent connectivity has been considered in delay-tolerant networking, mobile ad hoc networking, and disruption-aware communication. However, these studies often focus on data delivery reliability rather than deadline-constrained edge task execution. Industrial task scheduling requires not only successful data transfer, but also timely computation at gateways and result delivery before deadlines. This paper bridges this gap by jointly considering path reachability, relay/caching decisions, gateway workload, and task deadlines.

### 2.4 Research Gap

The above studies leave a gap in reliable edge task scheduling under intermittent industrial connectivity. Existing edge offloading works often assume available terminal-gateway links; UAV-assisted MEC works mainly focus on coverage or aerial computing; disruption-aware networking works do not fully address deadline-constrained edge task execution. This paper addresses this gap by introducing UAV relay and caching into intermittent-connectivity-aware edge task scheduling.

---

## 3. System Model

### 3.1 Network Model

We consider an industrial communication network consisting of a set of industrial terminals, a set of edge gateways, and one UAV. The set of terminals is denoted by

\[
\mathcal{N}=\{1,2,\ldots,N\},
\]

and the set of edge gateways is denoted by

\[
\mathcal{G}=\{1,2,\ldots,G\}.
\]

Each terminal periodically or event-triggeredly generates computation tasks. Edge gateways are deployed at fixed locations and provide computing resources. The UAV can move within the industrial area and serve as a mobile relay and temporary cache.

The system operates in discrete time slots indexed by \(t\in\{1,2,\ldots,T\}\). At each slot, terminal positions, link availability, gateway workloads, UAV position, UAV energy, and task queues are updated.

### 3.2 Task Model

A task generated by terminal \(n\) at slot \(t\) is represented by

\[
\mathcal{K}_{n,t}=\{D_{n,t}, C_{n,t}, T_{n,t}, \rho_{n,t}, \phi_{n,t}\},
\]

where \(D_{n,t}\) is the input data size, \(C_{n,t}\) is the required CPU cycles, \(T_{n,t}\) is the deadline, \(\rho_{n,t}\) is the task priority, and \(\phi_{n,t}\) is the task type. Typical industrial tasks include visual inspection, point-cloud processing, equipment-state monitoring, and process-data synchronization.

### 3.3 Intermittent Link Availability Model

Unlike conventional offloading models that assume continuously available terminal-gateway links, this paper introduces a binary link availability variable:

\[
a_{n,g}(t)\in\{0,1\},
\]

where \(a_{n,g}(t)=1\) indicates that terminal \(n\) can directly communicate with gateway \(g\) at slot \(t\), and \(a_{n,g}(t)=0\) indicates that the direct link is unavailable.

The availability of a direct link depends on distance, blockage, and temporal link state. A general model can be written as

\[
a_{n,g}(t)=\mathbb{I}\left(\mathrm{LoS}_{n,g}(t)=1,\ R_{n,g}(t)\geq R^{\min}\right),
\]

where \(\mathrm{LoS}_{n,g}(t)\) denotes whether the terminal-gateway path is blocked, \(R_{n,g}(t)\) is the achievable data rate, and \(R^{\min}\) is the minimum rate required for stable transmission.

To model temporal intermittency, the link state may further follow a two-state Markov process:

\[
Available \leftrightarrow Blocked.
\]

The transition probabilities can be adjusted to represent different blockage intensities.

### 3.4 UAV-Assisted Relay Link Model

When the direct terminal-gateway link is unavailable, the UAV may establish an assisted path. We define

\[
b_{n,u,g}(t)\in\{0,1\},
\]

where \(b_{n,u,g}(t)=1\) indicates that terminal \(n\) can reach gateway \(g\) through UAV \(u\) at slot \(t\). Since this paper considers one UAV in the basic version, the subscript \(u\) may be omitted when no ambiguity exists.

The UAV-assisted path is feasible if both terminal-UAV and UAV-gateway links are available:

\[
b_{n,u,g}(t)=\mathbb{I}\left(R_{n,u}(t)\geq R^{\min},\ R_{u,g}(t)\geq R^{\min}\right).
\]

### 3.5 UAV Cache Model

The UAV has limited cache capacity \(S_u^{\max}\). Let \(y_{n,u,t}^{cache}\in\{0,1\}\) indicate whether task \(\mathcal{K}_{n,t}\) is cached at the UAV. The cache constraint is

\[
\sum_n y_{n,u,t}^{cache}D_{n,t}\leq S_u^{\max}.
\]

Cached tasks can be forwarded to an edge gateway in a later slot if the UAV-gateway path becomes available and the remaining deadline is sufficient.

### 3.6 Computation Model

If task \(\mathcal{K}_{n,t}\) is processed by gateway \(g\), the computation time is

\[
\tau_{n,g,t}^{cmp}=\frac{C_{n,t}}{f_{n,g,t}},
\]

where \(f_{n,g,t}\) is the computing resource allocated by gateway \(g\) to task \(n\). Gateway computing resources satisfy

\[
\sum_n f_{n,g,t}\leq F_g^{\max}.
\]

The gateway queueing delay is denoted by \(q_{g,t}\).

### 3.7 Transmission and Execution Delay

If task \(\mathcal{K}_{n,t}\) is directly offloaded to gateway \(g\), its total delay is

\[
\tau_{n,g,t}^{dir}=\frac{D_{n,t}}{R_{n,g}(t)}+q_{g,t}+\frac{C_{n,t}}{f_{n,g,t}}.
\]

If the task is relayed through the UAV, the total delay is

\[
\tau_{n,u,g,t}^{rel}=\frac{D_{n,t}}{R_{n,u}(t)}+\frac{D_{n,t}}{R_{u,g}(t)}+q_{g,t}+\frac{C_{n,t}}{f_{n,g,t}}.
\]

If the task is cached at the UAV and forwarded later, the total delay is

\[
\tau_{n,u,g,t}^{cache}=\frac{D_{n,t}}{R_{n,u}(t)}+w_{u,g}(t)+\frac{D_{n,t}}{R_{u,g}(t')}+q_{g,t'}+\frac{C_{n,t}}{f_{n,g,t'}},
\]

where \(w_{u,g}(t)\) is the waiting time before a feasible UAV-gateway forwarding opportunity appears.

### 3.8 UAV Energy Model

The UAV energy consumption includes movement energy, relay communication energy, caching energy, and optional lightweight preprocessing energy:

\[
E_u(t)=E_u^{fly}(t)+E_u^{rel}(t)+E_u^{cache}(t)+E_u^{pre}(t).
\]

The UAV energy constraint is

\[
E_u^{remain}(t)\geq E_u^{min}.
\]

---

## 4. Problem Formulation

### 4.1 Decision Variables

For each task, the scheduler decides among local execution, direct edge offloading, UAV relay offloading, UAV caching, and dropping. The corresponding binary variables are defined as

\[
x_{n,t}^{loc},\quad x_{n,g,t}^{dir},\quad x_{n,u,g,t}^{rel},\quad x_{n,u,t}^{cache},\quad x_{n,t}^{drop}\in\{0,1\}.
\]

Each task can be assigned to at most one execution mode:

\[
x_{n,t}^{loc}+\sum_g x_{n,g,t}^{dir}+\sum_{u,g}x_{n,u,g,t}^{rel}+\sum_u x_{n,u,t}^{cache}+x_{n,t}^{drop}=1.
\]

### 4.2 Task Success Indicator

A task is successful if it is completed before its deadline. The success indicator is

\[
s_{n,t}=\mathbb{I}(\tau_{n,t}^{total}\leq T_{n,t}).
\]

### 4.3 Objective Function

The objective is to maximize priority-weighted task completion while penalizing delay and UAV assistance cost:

\[
\max \sum_{t}\sum_{n}\rho_{n,t}s_{n,t}
-\lambda_1\sum_t\sum_n \tau_{n,t}^{total}
-\lambda_2\sum_t E_u(t)
-\lambda_3\sum_t C_u^{cache}(t)
-\lambda_4\sum_t C_u^{rel}(t).
\]

### 4.4 Constraints

Direct offloading is feasible only when the direct terminal-gateway link is available:

\[
x_{n,g,t}^{dir}\leq a_{n,g}(t).
\]

UAV relay offloading is feasible only when the UAV-assisted path is available:

\[
x_{n,u,g,t}^{rel}\leq b_{n,u,g}(t).
\]

The deadline constraint is

\[
\tau_{n,t}^{total}\leq T_{n,t}\quad \text{if}\quad s_{n,t}=1.
\]

Gateway computing resources satisfy

\[
\sum_n f_{n,g,t}\leq F_g^{\max},\quad \forall g,t.
\]

UAV cache capacity satisfies

\[
\sum_n x_{n,u,t}^{cache}D_{n,t}\leq S_u^{\max},\quad \forall u,t.
\]

UAV energy satisfies

\[
E_u^{remain}(t)\geq E_u^{min},\quad \forall u,t.
\]

This problem is a mixed-integer scheduling problem with intermittent link constraints, deadline constraints, and coupled relay/cache decisions. Solving it exactly in real time is computationally expensive, motivating the structured scheduling framework introduced in the next section.

---

## 5. Proposed Intermittent-Connectivity-Aware Scheduling Framework

### 5.1 Design Principle

The proposed framework is designed based on two observations. First, UAV assistance should be reserved for terminals that are likely to suffer from connectivity-induced task failures. Second, once the set of high-risk terminals is identified, task-level decisions should be made quickly using deadline and feasibility checks.

Accordingly, the framework contains two modules:

1. **Connectivity-risk-aware UAV assistance selection:** identifies terminals or areas that require UAV relay/cache support.
2. **Deadline-aware task scheduling:** decides among direct offloading, UAV relay, UAV caching, local execution, and dropping.

### 5.2 Connectivity Interruption Risk Score

For each terminal, we define a connectivity interruption risk score:

\[
\Gamma_{n,t}=\omega_1(1-\bar{a}_{n}(t))+\omega_2\frac{D_{n,t}}{D^{\max}}+\omega_3\frac{\rho_{n,t}}{\rho^{\max}}+\omega_4\frac{1}{T_{n,t}^{remain}},
\]

where \(\bar{a}_{n}(t)\) is the recent direct-link availability ratio of terminal \(n\), \(D_{n,t}\) is the task size, \(\rho_{n,t}\) is the priority, and \(T_{n,t}^{remain}\) is the remaining deadline.

Terminals with higher \(\Gamma_{n,t}\) are more likely to benefit from UAV assistance.

### 5.3 Task Urgency Score

For task-level scheduling, we define a task urgency score:

\[
\Pi_{n,t}=\eta_1\rho_{n,t}+\eta_2\frac{1}{T_{n,t}^{remain}}+\eta_3(1-\max_g a_{n,g}(t))+\eta_4\frac{D_{n,t}}{D^{\max}}.
\]

Tasks are sorted in descending order of \(\Pi_{n,t}\). High-priority, urgent, disconnected, and large tasks are scheduled earlier.

### 5.4 Scheduling Rules

For each task, the scheduler applies the following rules:

1. **Direct edge offloading:** If a gateway is directly reachable and the task can meet its deadline considering gateway queueing delay, the task is directly offloaded.
2. **UAV relay offloading:** If no feasible direct path exists but a UAV-assisted relay path is available and deadline-feasible, the task is relayed through the UAV.
3. **UAV caching:** If immediate forwarding is infeasible but the task has sufficient slack time and UAV cache is available, the task is cached at the UAV for delayed forwarding.
4. **Local execution:** If local execution is deadline-feasible, the task is processed locally.
5. **Task dropping or degradation:** If all options fail, the task is dropped or degraded.

### 5.5 Algorithm Pseudocode

**Algorithm 1: Intermittent-Connectivity-Aware UAV Relay and Caching Scheduling**

**Input:** terminal set \(\mathcal{N}\), gateway set \(\mathcal{G}\), UAV state, task queues, link states, gateway queues.  
**Output:** scheduling decisions and task completion states.

1. Initialize terminal positions, gateway positions, UAV position, UAV energy, and queues.
2. For each time slot \(t\):
3. Update direct link availability \(a_{n,g}(t)\) and UAV-assisted link availability \(b_{n,u,g}(t)\).
4. Update gateway queues, UAV cache state, and UAV remaining energy.
5. For each terminal \(n\), compute connectivity interruption risk \(\Gamma_{n,t}\).
6. Select high-risk terminals or areas for UAV assistance.
7. Collect newly arrived tasks.
8. For each task, compute task urgency score \(\Pi_{n,t}\).
9. Sort tasks in descending order of \(\Pi_{n,t}\).
10. For each task in the sorted list:
11. Check feasible direct gateway offloading candidates.
12. If a direct candidate satisfies the deadline, assign the task to the best direct gateway.
13. Else check feasible UAV relay candidates.
14. If a UAV relay candidate satisfies the deadline, relay the task through UAV.
15. Else if UAV cache is available and the task has sufficient slack time, cache the task at UAV.
16. Else if local execution satisfies the deadline, execute the task locally.
17. Else drop or degrade the task.
18. Update gateway queue, UAV cache, UAV energy, and task completion state.
19. End for.
20. End for.

### 5.6 Complexity Analysis

Let \(N\) be the number of terminals, \(G\) the number of gateways, and \(U\) the number of UAVs. Computing connectivity interruption risks requires \(O(NG)\) link checks. Sorting tasks requires \(O(N\log N)\). For each task, checking direct gateway candidates requires \(O(G)\), and checking UAV relay candidates requires \(O(UG)\). Therefore, the per-slot complexity is approximately

\[
O(NG+N\log N+N(G+UG)).
\]

For the single-UAV case, the complexity reduces to

\[
O(NG+N\log N),
\]

which is suitable for real-time scheduling in industrial edge networks.

---

## 6. Simulation Setup

### 6.1 Network Scenario

We consider a two-dimensional industrial area with fixed edge gateways, moving or static terminals, and one UAV. The industrial area contains metallic blockage regions representing large equipment, production structures, or temporary obstacles. If the line segment between a terminal and a gateway intersects a blockage region, the corresponding direct link becomes unavailable with a high probability.

A typical setup is as follows:

| Parameter | Value |
|---|---|
| Industrial area | \(200\times 100\,m^2\) |
| Number of terminals | 20--80 |
| Number of gateways | 3--5 |
| Number of UAVs | 1 |
| Task data size | 5--50 MB |
| Task deadline | 0.2--2 s |
| UAV cache capacity | 100--500 MB |
| Gateway CPU capacity | scenario-dependent |
| Link state model | geometry blockage + Markov transition |

### 6.2 Baseline Algorithms

The proposed method should be compared with the following baselines:

1. **Direct-Offloading Only:** Tasks can only be offloaded through direct terminal-gateway links.
2. **Greedy Nearest Gateway:** Each task is assigned to the nearest reachable gateway.
3. **Deadline-Aware Offloading without UAV:** Tasks are assigned according to deadline feasibility and gateway workload, but without UAV assistance.
4. **UAV Relay Greedy:** UAV assists the nearest disconnected terminal without considering task priority or urgency.
5. **UAV Relay Only:** UAV supports relay but not caching.
6. **UAV Cache Only:** UAV supports caching but not relay forwarding.
7. **Proposed:** The full intermittent-connectivity-aware UAV relay and caching framework.

### 6.3 Evaluation Metrics

The following metrics are used:

1. **Task completion ratio:**

\[
\frac{\sum_{t,n}s_{n,t}}{\sum_{t,n}1}.
\]

2. **Priority-weighted task completion ratio:**

\[
\frac{\sum_{t,n}\rho_{n,t}s_{n,t}}{\sum_{t,n}\rho_{n,t}}.
\]

3. **Average task delay:** average delay of successfully completed tasks.

4. **Connectivity-induced failure ratio:**

\[
\frac{\text{number of tasks failed due to unavailable paths}}{\text{total number of failed tasks}}.
\]

5. **UAV assistance gain:** difference in task completion ratio between the proposed method and the no-UAV baseline.

6. **UAV energy consumption:** total relay, cache, and movement energy.

7. **Cache forwarding success ratio:** proportion of cached tasks successfully forwarded before deadlines.

8. **Scheduling runtime:** average algorithm runtime per slot.

### 6.4 Experiment Design

The experiments should include:

1. Impact of blockage probability on task completion ratio.
2. Impact of blockage probability on connectivity-induced failure ratio.
3. Impact of terminal density on task completion and delay.
4. Impact of UAV cache capacity on cache forwarding success.
5. Impact of task deadline tightness on high-priority task completion.
6. Ablation study of relay, cache, risk scoring, and priority awareness.
7. Runtime comparison under different network sizes.

---

## 7. Results and Discussion

This section should be completed after simulations are conducted. The expected structure is as follows.

### 7.1 Impact of Intermittent Connectivity

This experiment compares different methods under increasing blockage probability. The expected finding is that direct-offloading-only and nearest-gateway methods suffer significant completion degradation as blockage becomes more severe, while the proposed framework maintains higher completion ratio by using UAV relay and cache assistance.

### 7.2 Connectivity-Induced Failure Analysis

This experiment focuses on the proportion of task failures caused by unavailable communication paths. The proposed method should reduce connectivity-induced failures by restoring temporary offloading paths through UAV assistance.

### 7.3 High-Priority Task Reliability

This experiment evaluates whether high-priority tasks are better protected. Since the proposed method includes task priority and deadline urgency in the scheduling score, it should achieve higher priority-weighted completion than non-priority-aware baselines.

### 7.4 Relay and Cache Ablation

This experiment compares the full method with relay-only, cache-only, and no-risk-scoring variants. The purpose is to show that relay provides immediate path restoration, caching provides delay-tolerant recovery, and risk scoring improves UAV assistance efficiency.

### 7.5 Runtime and Scalability

This experiment evaluates scheduling runtime as the number of terminals increases. The proposed method should remain suitable for real-time scheduling due to its structured heuristic design.

---

## 8. Conclusion

This paper investigated intermittent-connectivity-aware UAV relay and caching for reliable edge task scheduling in industrial communication networks. Unlike conventional offloading models that assume continuously available terminal-gateway links, this work explicitly modeled link reachability as a scheduling constraint. A UAV was introduced as a mobile relay and temporary cache to restore offloading paths under intermittent connectivity. A structured scheduling framework was developed to combine connectivity interruption risk evaluation with deadline-aware task offloading, relay, caching, local execution, and dropping decisions. The proposed framework provides a practical way to improve task completion, high-priority task reliability, and service continuity in industrial networks with intermittent connectivity.

Future work will consider multi-UAV coordination, real-world industrial channel measurements, and integration with digital twin-based network state prediction.

---

## Notes for Completion Before Submission

1. Replace the generic related-work descriptions with concrete references.
2. Run simulations and replace Section 7 expected discussion with actual numerical results.
3. Add figures for system model, algorithm workflow, and all experimental results.
4. Add parameter table and baseline implementation details.
5. Ensure the manuscript emphasizes communication-network scheduling rather than only industrial application background.
6. For Computer Communications, keep the scope focused on intermittent connectivity, relay/caching, edge scheduling, and network performance evaluation.

