






class TestPackage(StoreObject):
    """Пакет преподавателя. ID = "<task>@<package_tag>".

    package_tag — версия пакета для provenance; статусы/вердикты его в ключ
    не включают, а зависят от компонентных хэшей (reference/validator/settings)."""

    __test__ = False
    package_tag: str
    reference_hash: str
    validator_hash: str
    settings_hash: str
    ref_tests_hash: str
    negatives_hash: str
    files: dict[str, bytes]
    settings: dict
    _public_fields: set[str] = StoreObject._public_fields | {"package_tag"}
    _is_versioned: bool = False

    def __init__(
        self,
        package_tag: str = None,
        reference_hash: str = None,
        validator_hash: str = None,
        settings_hash: str = None,
        ref_tests_hash: str = None,
        negatives_hash: str = None,
        files: dict = None,
        settings: dict = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.package_tag = package_tag
        self.reference_hash = reference_hash
        self.validator_hash = validator_hash
        self.settings_hash = settings_hash
        self.ref_tests_hash = ref_tests_hash
        self.negatives_hash = negatives_hash
        self.files = files
        self.settings = settings


class PackageStatus(StoreObject):
    """Результат квалификации пакета. ID = ID пакета. env_hash — окружение."""

    ok: bool
    errors: list[str]
    warnings: list[str]
    env_hash: str
    _public_fields: set[str] = StoreObject._public_fields | {"ok"}
    _is_versioned: bool = False

    def __init__(
        self,
        ok: bool = None,
        errors: list = None,
        warnings: list = None,
        env_hash: str = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.ok = ok
        self.errors = errors
        self.warnings = warnings
        self.env_hash = env_hash


class ParseReport(StoreObject):
    """Результат разбора одной версии домашки. ID = "<user>:<task>", версия по timestamp."""

    homework_ID: str
    ok: bool
    solution_hash: str
    diagnostics: list[dict]
    _public_fields: set[str] = StoreObject._public_fields | {"ok"}
    _is_versioned: bool = True

    def __init__(
        self, homework_ID: str = None, ok: bool = None, solution_hash: str = None, diagnostics: list = None, **kwargs
    ):
        super().__init__(**kwargs)
        self.homework_ID = homework_ID
        self.ok = ok
        self.solution_hash = solution_hash
        self.diagnostics = diagnostics


class TestCase(StoreObject):
    """Тест автора. ID = "<author>:<task>/<name>", версия по timestamp теста."""

    __test__ = False
    name: str
    source: str
    input: bytes
    input_hash: str
    _public_fields: set[str] = StoreObject._public_fields | {"name", "source", "input_hash"}
    _is_versioned: bool = True

    def __init__(
        self,
        name: str = None,
        source: str = None,
        input: bytes = None,
        input_hash: str = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.name = name
        self.source = source
        self.input = input
        self.input_hash = input_hash


class TestStatus(StoreObject):
    """Квалификация входа. ID = status_key(input_hash, decision_value, expected_value).

    env_hash — окружение, в котором получено решение. Если окружение изменилось,
    статус считается промахом кэша и переквалифицируется."""

    __test__ = False
    input_hash: str
    env_hash: str
    decision_value_hash: str
    expected_value_hash: str
    status: str
    reason: str
    expected_output: bytes
    _public_fields: set[str] = StoreObject._public_fields | {"status"}
    _is_versioned: bool = False

    def __init__(
        self,
        input_hash: str = None,
        env_hash: str = None,
        decision_value_hash: str = None,
        expected_value_hash: str = None,
        status: str = None,
        reason: str = None,
        expected_output: bytes = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.input_hash = input_hash
        self.env_hash = env_hash
        self.decision_value_hash = decision_value_hash
        self.expected_value_hash = expected_value_hash
        self.status = status
        self.reason = reason
        self.expected_output = expected_output


class TestValidation(StoreObject):
    """Кэш input-валидатора: ID = validation_key(validator_hash, input_hash)."""

    __test__ = False
    input_hash: str
    validator_hash: str
    status: str
    reason: str
    _public_fields: set[str] = StoreObject._public_fields | {"status"}
    _is_versioned: bool = False

    def __init__(
        self,
        input_hash: str = None,
        validator_hash: str = None,
        status: str = None,
        reason: str = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.input_hash = input_hash
        self.validator_hash = validator_hash
        self.status = status
        self.reason = reason


class RunResult(StoreObject):
    """Сырой прогон. ID = run_key(program_hash, input_hash, limits_hash, env_hash).

    value_hash — семантическое значение прогона (termination/exit/stdout/failure);
    метрики cpu/wall/max_rss в него не входят."""

    program_hash: str
    input_hash: str
    limits_hash: str
    env_hash: str
    value_hash: str
    termination: str
    exit_code: int
    cpu: float
    wall: float
    max_rss: int
    stdout: bytes
    stdout_hash: str
    stdout_size: int
    stderr: bytes
    stdout_complete: bool
    _public_fields: set[str] = StoreObject._public_fields | {"termination", "exit_code", "cpu"}
    _is_versioned: bool = False

    def __init__(
        self,
        program_hash: str = None,
        input_hash: str = None,
        limits_hash: str = None,
        env_hash: str = None,
        value_hash: str = None,
        termination: str = None,
        exit_code: int = None,
        cpu: float = None,
        wall: float = None,
        max_rss: int = None,
        stdout: bytes = None,
        stdout_hash: str = None,
        stdout_size: int = None,
        stderr: bytes = None,
        stdout_complete: bool = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        kwargs.setdefault("TASK_ID", "")
        super().__init__(**kwargs)
        self.program_hash = program_hash
        self.input_hash = input_hash
        self.limits_hash = limits_hash
        self.env_hash = env_hash
        self.value_hash = value_hash
        self.termination = termination
        self.exit_code = exit_code
        self.cpu = cpu
        self.wall = wall
        self.max_rss = max_rss
        self.stdout = stdout
        self.stdout_hash = stdout_hash
        self.stdout_size = stdout_size
        self.stderr = stderr
        self.stdout_complete = stdout_complete


class Outcome(StoreObject):
    """Чистая интерпретация одного результата. ID = outcome_key(run, expected, compare).

    Одна строка на различную сигнатуру: смена compare пересчитывает только
    различные сигнатуры, а не все пары."""

    verdict: str
    run_value_hash: str
    expected_value_hash: str
    compare_hash: str
    _public_fields: set[str] = StoreObject._public_fields | {"verdict"}
    _is_versioned: bool = False

    def __init__(
        self,
        verdict: str = None,
        run_value_hash: str = None,
        expected_value_hash: str = None,
        compare_hash: str = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        kwargs.setdefault("TASK_ID", "")
        super().__init__(**kwargs)
        self.verdict = verdict
        self.run_value_hash = run_value_hash
        self.expected_value_hash = expected_value_hash
        self.compare_hash = compare_hash


class Verdict(StoreObject):
    """Факт-вердикт: кто, какое решение, на каком входе. ID = verdict_key(user, task, solution, input).

    Строка вердикта живёт в Outcome; здесь только сигнатура (run_value, expected_value)."""

    solution_hash: str
    input_hash: str
    run_value_hash: str
    expected_value_hash: str
    package_tag: str
    run_ID: str
    _public_fields: set[str] = StoreObject._public_fields | {"input_hash"}
    _is_versioned: bool = False

    def __init__(
        self,
        solution_hash: str = None,
        input_hash: str = None,
        run_value_hash: str = None,
        expected_value_hash: str = None,
        package_tag: str = None,
        run_ID: str = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.solution_hash = solution_hash
        self.input_hash = input_hash
        self.run_value_hash = run_value_hash
        self.expected_value_hash = expected_value_hash
        self.package_tag = package_tag
        self.run_ID = run_ID


class Pool(StoreObject):
    """Пул тестов раунда. ID = pool_key(task, package_tag, entries)."""

    __test__ = False
    package_tag: str
    entries: list[str]
    _public_fields: set[str] = StoreObject._public_fields | {"package_tag"}
    _is_versioned: bool = False

    def __init__(self, package_tag: str = None, entries: list = None, **kwargs):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.package_tag = package_tag
        self.entries = entries


class TestRun(StoreObject):
    """Снимок команды тестирования. ID = "<task>:<kind>", версия по времени старта."""

    __test__ = False
    kind: str
    package_tag: str
    pool_ID: str
    solutions_digest: str
    solutions_count: int
    round_digest: str
    complete: bool
    env_hash: str
    _public_fields: set[str] = StoreObject._public_fields | {"kind", "round_digest", "complete"}
    _is_versioned: bool = True

    def __init__(
        self,
        kind: str = None,
        package_tag: str = None,
        pool_ID: str = None,
        solutions_digest: str = None,
        solutions_count: int = None,
        round_digest: str = None,
        complete: bool = None,
        env_hash: str = None,
        **kwargs,
    ):
        kwargs.setdefault("USER_ID", "")
        super().__init__(**kwargs)
        self.kind = kind
        self.package_tag = package_tag
        self.pool_ID = pool_ID
        self.solutions_digest = solutions_digest
        self.solutions_count = solutions_count
        self.round_digest = round_digest
        self.complete = complete
        self.env_hash = env_hash
