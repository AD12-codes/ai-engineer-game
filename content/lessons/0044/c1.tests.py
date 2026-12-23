from challenge import decide, matches, statement_matches

MODEL = "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-micro-v1:0"
INDEX = "arn:aws:s3vectors:us-east-1:111122223333:bucket/ragdocs-vectors/index/chunks"

SERVER = [
    {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"], "Resource": [MODEL]},
    {"Effect": "Allow", "Action": "bedrock:Rerank", "Resource": "*"},
    {"Effect": "Allow", "Action": ["s3vectors:QueryVectors", "s3vectors:GetVectors"], "Resource": INDEX},
    {"Effect": "Allow", "Action": ["ecr:BatchGetImage"], "Resource": "arn:aws:ecr:us-east-1:111122223333:repository/ragdocs-*"},
]


def test_star_matches_any_run_of_characters():
    """* stands for any run of characters, including none; everything else is literal."""
    assert matches("*", "anything") is True, "'*' should match any value"
    assert matches("arn:aws:ecr:*:repository/ragdocs-*", "arn:aws:ecr:us-east-1:1:repository/ragdocs-api") is True
    assert matches("ragdocs-*", "ragdocs-") is True, "* may stand for nothing at all"
    assert matches("bedrock:Invoke*", "bedrock:Rerank") is False, "'bedrock:Invoke*' must not match 'bedrock:Rerank'"
    assert matches("ragdocs", "ragdocs-api") is False, "without a *, the whole value must be equal; check the argument order of fnmatchcase"


def test_a_statement_needs_both_action_and_resource():
    """A statement matches only when an action and a resource both fit; each may be a string or a list."""
    statement = SERVER[0]
    assert statement_matches(statement, "bedrock:InvokeModel", MODEL) is True
    assert statement_matches(statement, "bedrock:InvokeModel", MODEL + "-other") is False, "right action, wrong resource must not match"
    assert statement_matches(statement, "bedrock:Rerank", MODEL) is False, "wrong action, right resource must not match"
    assert statement_matches(SERVER[1], "bedrock:Rerank", "anything") is True, "Action and Resource given as single strings must work too"


def test_actions_ignore_case_and_resources_do_not():
    """Action names are compared without regard to case; resource names are compared exactly."""
    assert statement_matches(SERVER[0], "bedrock:invokemodel", MODEL) is True, "action names are not case-sensitive"
    assert statement_matches(SERVER[0], "bedrock:InvokeModel", MODEL.upper()) is False, "resources are case-sensitive"


def test_allowed_when_a_statement_matches():
    """A request that fits an Allow statement, and no Deny, is allowed."""
    got = decide(SERVER, "s3vectors:QueryVectors", INDEX)
    assert got == "allow", f"expected 'allow', got {got!r}"
    got = decide(SERVER, "ecr:BatchGetImage", "arn:aws:ecr:us-east-1:111122223333:repository/ragdocs-fastpath")
    assert got == "allow", f"expected 'allow' through the ragdocs-* wildcard, got {got!r}"


def test_nothing_is_allowed_by_default():
    """A request no statement matches is an implicit deny, and so is any request against an empty policy."""
    got = decide(SERVER, "s3vectors:PutVectors", INDEX)
    assert got == "implicit deny", f"PutVectors is not listed, expected 'implicit deny', got {got!r}"
    got = decide([], "bedrock:InvokeModel", MODEL)
    assert got == "implicit deny", f"an empty policy allows nothing, got {got!r}"


def test_deny_wins_wherever_it_stands():
    """An explicit Deny beats an Allow whether it comes before or after it."""
    deny = {"Effect": "Deny", "Action": "bedrock:*", "Resource": "arn:aws:bedrock:*::foundation-model/amazon.nova-micro*"}
    for policy in ([*SERVER, deny], [deny, *SERVER]):
        got = decide(policy, "bedrock:InvokeModel", MODEL)
        assert got == "explicit deny", f"expected 'explicit deny' regardless of order, got {got!r}"
    got = decide([*SERVER, deny], "s3vectors:QueryVectors", INDEX)
    assert got == "allow", f"a Deny that does not match the request must not block it, got {got!r}"


def test_a_deny_alone_is_still_explicit():
    """A matching Deny with no Allow anywhere is reported as an explicit deny, not an implicit one."""
    deny = [{"Effect": "Deny", "Action": "*", "Resource": "*"}]
    got = decide(deny, "iam:CreateUser", "arn:aws:iam::111122223333:user/x")
    assert got == "explicit deny", f"expected 'explicit deny', got {got!r}"
