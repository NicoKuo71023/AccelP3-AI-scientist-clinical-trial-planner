from ai_scientist_trial_planner.orchestrator import TrialPlanningOrchestrator


def main() -> None:
    question = (
        "Drug X reduces time to recovery in influenza. "
        "Phase 2 showed around 20% improvement."
    )

    result = TrialPlanningOrchestrator().run(question)

    print("Intake:", result.intake.model_dump())
    print("Literature QC:", result.literature_qc.model_dump())
    print("Plan:", result.trial_plan.model_dump())
    print("Critic:", result.critic_output.model_dump())
    print("Log Path:", result.log_path)


if __name__ == "__main__":
    main()
