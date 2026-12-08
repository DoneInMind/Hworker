





class TestPackage(Base):
    __tablename__ = "test_package"
    __test__ = False

    package_tag: Mapped[str] = mapped_column(String)
    reference_hash: Mapped[str] = mapped_column(String)
    validator_hash: Mapped[str] = mapped_column(String)
    settings_hash: Mapped[str] = mapped_column(String)
    ref_tests_hash: Mapped[str] = mapped_column(String)
    negatives_hash: Mapped[str] = mapped_column(String)
    files: Mapped[dict] = mapped_column(PickleType)
    settings: Mapped[dict] = mapped_column(PickleType)


class PackageStatus(Base):
    __tablename__ = "package_status"

    ok: Mapped[bool] = mapped_column(Boolean)
    errors: Mapped[list] = mapped_column(PickleType)
    warnings: Mapped[list] = mapped_column(PickleType)
    env_hash: Mapped[str] = mapped_column(String)


class ParseReport(Base):
    __tablename__ = "parse_report"
    __table_args__ = (Index("ix_parse_report_task_user", "TASK_ID", "USER_ID"),)

    homework_ID: Mapped[str] = mapped_column(String)
    ok: Mapped[bool] = mapped_column(Boolean)
    solution_hash: Mapped[str] = mapped_column(String)
    diagnostics: Mapped[list] = mapped_column(PickleType)


class TestCase(Base):
    __tablename__ = "test_case"
    __test__ = False
    __table_args__ = (
        Index("ix_test_case_task_user", "TASK_ID", "USER_ID"),
        Index("ix_test_case_input_hash", "input_hash"),
    )

    name: Mapped[str] = mapped_column(String)
    source: Mapped[str] = mapped_column(String)
    input: Mapped[bytes] = mapped_column(LargeBinary)
    input_hash: Mapped[str] = mapped_column(String)


class TestStatus(Base):
    __tablename__ = "test_status"
    __test__ = False
    __table_args__ = (
        Index("ix_test_status_input_hash", "input_hash"),
        Index("ix_test_status_decision", "decision_value_hash"),
        Index("ix_test_status_expected", "expected_value_hash"),
    )

    input_hash: Mapped[str] = mapped_column(String)
    env_hash: Mapped[str] = mapped_column(String)
    decision_value_hash: Mapped[str] = mapped_column(String)
    expected_value_hash: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(String)
    expected_output: Mapped[bytes] = mapped_column(LargeBinary)


class TestValidation(Base):
    __tablename__ = "test_validation"
    __test__ = False
    __table_args__ = (
        Index("ix_test_validation_input_hash", "input_hash"),
        Index("ix_test_validation_validator_hash", "validator_hash"),
    )

    input_hash: Mapped[str] = mapped_column(String)
    validator_hash: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(String)


class RunResult(Base):
    __tablename__ = "run_result"
    __table_args__ = (
        Index("ix_run_result_input_hash", "input_hash"),
        Index("ix_run_result_program_hash", "program_hash"),
        Index("ix_run_result_value_hash", "value_hash"),
    )

    program_hash: Mapped[str] = mapped_column(String)
    input_hash: Mapped[str] = mapped_column(String)
    limits_hash: Mapped[str] = mapped_column(String)
    env_hash: Mapped[str] = mapped_column(String)
    value_hash: Mapped[str] = mapped_column(String)
    termination: Mapped[str] = mapped_column(String)
    exit_code: Mapped[int] = mapped_column(Integer)
    cpu: Mapped[float] = mapped_column(Float)
    wall: Mapped[float] = mapped_column(Float)
    max_rss: Mapped[int] = mapped_column(Integer)
    stdout: Mapped[bytes] = mapped_column(LargeBinary)
    stdout_hash: Mapped[str] = mapped_column(String)
    stdout_size: Mapped[int] = mapped_column(Integer)
    stderr: Mapped[bytes] = mapped_column(LargeBinary)
    stdout_complete: Mapped[bool] = mapped_column(Boolean)


class Outcome(Base):
    __tablename__ = "outcome"
    __table_args__ = (
        Index("ix_outcome_run_value", "run_value_hash"),
        Index("ix_outcome_expected", "expected_value_hash"),
        Index("ix_outcome_compare", "compare_hash"),
    )

    verdict: Mapped[str] = mapped_column(String)
    run_value_hash: Mapped[str] = mapped_column(String)
    expected_value_hash: Mapped[str] = mapped_column(String)
    compare_hash: Mapped[str] = mapped_column(String)


class Verdict(Base):
    __tablename__ = "verdict"
    __table_args__ = (
        Index("ix_verdict_task_user", "TASK_ID", "USER_ID"),
        Index("ix_verdict_solution_hash", "solution_hash"),
        Index("ix_verdict_input_hash", "input_hash"),
        Index("ix_verdict_run_value", "run_value_hash"),
        Index("ix_verdict_expected", "expected_value_hash"),
        Index("ix_verdict_run_id", "run_ID"),
    )

    solution_hash: Mapped[str] = mapped_column(String)
    input_hash: Mapped[str] = mapped_column(String)
    run_value_hash: Mapped[str] = mapped_column(String)
    expected_value_hash: Mapped[str] = mapped_column(String)
    package_tag: Mapped[str] = mapped_column(String)
    run_ID: Mapped[str] = mapped_column(String)


class Pool(Base):
    __tablename__ = "pool"
    __test__ = False
    __table_args__ = (Index("ix_pool_package_tag", "package_tag"),)

    package_tag: Mapped[str] = mapped_column(String)
    entries: Mapped[list] = mapped_column(PickleType)


class TestRun(Base):
    __tablename__ = "test_run"
    __test__ = False
    __table_args__ = (
        Index("ix_test_run_task_kind", "TASK_ID", "kind"),
        Index("ix_test_run_package_tag", "package_tag"),
        Index("ix_test_run_pool", "pool_ID"),
        Index("ix_test_run_round_digest", "round_digest"),
    )

    kind: Mapped[str] = mapped_column(String)
    package_tag: Mapped[str] = mapped_column(String)
    pool_ID: Mapped[str] = mapped_column(String)
    solutions_digest: Mapped[str] = mapped_column(String)
    solutions_count: Mapped[int] = mapped_column(Integer)
    round_digest: Mapped[str] = mapped_column(String)
    complete: Mapped[bool] = mapped_column(Boolean)
    env_hash: Mapped[str] = mapped_column(String)
