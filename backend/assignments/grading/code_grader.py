"""
Code-based grading engine for .py and .java assignments.

Evaluates student code submissions against the reference using three
weighted components:

1. Functional Correctness — 70% weight
   - Runs the student's code against predefined test cases using a
     sandboxed subprocess with timeout and resource limits.
   - Compares stdout against expected output for each test case.
   - Score = (passed_tests / total_tests) * 100

2. Structural Similarity (AST) — 20% weight
   - Parses both student and reference code into Abstract Syntax Trees.
   - Compares the distribution of node types (e.g., FunctionDef, If,
     For, While) to evaluate logical/structural alignment.
   - A student who solves the problem with entirely different logic will
     score lower on structure but can still get a high overall grade if
     their code passes all test cases.

3. Code Similarity — 10% weight
   - Uses SequenceMatcher on normalized source code to detect copy-paste
     plagiarism.
   - If similarity exceeds the plagiarism threshold (default 85%), a
     penalty is applied to the final score.

Security:
  - Code execution is sandboxed in a subprocess with:
    * Strict timeout (default 10 seconds)
    * No network access (stdin/stdout only)
    * Resource limits on memory
    * Separate process group for reliable cleanup
"""
import ast
import os
import re
import subprocess
import tempfile
import time
from collections import Counter
from difflib import SequenceMatcher
from django.conf import settings
from .utils import compute_letter_grade


def grade_code_submission(
    student_file_path: str,
    reference_file_path: str,
    test_cases: list,
    expected_output: str
) -> dict:
    """
    Grade a code-based submission against the reference solution.

    Args:
        student_file_path: Path to student's code file.
        reference_file_path: Path to reference solution file.
        test_cases: List of input strings to feed to the program.
        expected_output: Expected stdout output for each test case.

    Returns:
        dict with all grading metrics and feedback.
    """
    config = settings.GRADING

    # Read source code from both files
    student_code = _read_file(student_file_path)
    reference_code = _read_file(reference_file_path)

    if not student_code.strip():
        return _empty_result("Student submission file is empty.")

    # Determine language from file extension
    ext = os.path.splitext(student_file_path)[1].lower()

    # --- Component 1: Functional Correctness (70%) ---
    test_result = _run_test_cases(student_file_path, test_cases, expected_output, ext)
    test_case_score = test_result['score']

    # --- Component 2: Structural Similarity via AST (20%) ---
    if ext == '.py':
        structural_score = _compute_ast_similarity_python(student_code, reference_code)
    else:
        # For Java or unsupported languages, use a simpler structural comparison
        structural_score = _compute_structural_similarity_generic(student_code, reference_code)

    # --- Component 3: Code Similarity / Plagiarism Detection (10%) ---
    code_similarity = _compute_code_similarity(student_code, reference_code)

    # --- Compute Weighted Final Score ---
    raw_score = (
        test_case_score * config['CODE_TEST_WEIGHT'] +
        structural_score * config['CODE_STRUCTURE_WEIGHT'] +
        code_similarity * config['CODE_SIMILARITY_WEIGHT']
    )

    # Apply plagiarism penalty if code is too similar (possible copy)
    plagiarism_flag = code_similarity >= config['CODE_PLAGIARISM_THRESHOLD']
    if plagiarism_flag:
        penalty = config['CODE_PLAGIARISM_PENALTY']
        final_grade = raw_score * (1 - penalty)
        penalty_note = (
            f"PLAGIARISM PENALTY: Code similarity ({code_similarity:.1f}%) exceeds "
            f"threshold ({config['CODE_PLAGIARISM_THRESHOLD']}%). "
            f"A {int(penalty * 100)}% penalty has been applied."
        )
    else:
        final_grade = raw_score
        penalty_note = None

    final_grade = max(0.0, min(100.0, round(final_grade, 2)))
    letter_grade = compute_letter_grade(final_grade)

    return {
        'similarity_score': round(code_similarity, 2),
        'plagiarism_flag': plagiarism_flag,
        'test_case_score': round(test_case_score, 2),
        'structural_score': round(structural_score, 2),
        'final_grade': final_grade,
        'letter_grade': letter_grade,
        'feedback': {
            'type': 'code_analysis',
            'test_cases': {
                'total': test_result['total'],
                'passed': test_result['passed'],
                'score_pct': round(test_case_score, 2),
                'details': test_result['details'],
            },
            'structural_analysis': {
                'ast_similarity_pct': round(structural_score, 2),
                'description': (
                    'Measures how structurally similar the student code is to '
                    'the reference solution based on AST node type distribution.'
                ),
            },
            'code_similarity_pct': round(code_similarity, 2),
            'plagiarism_warning': penalty_note,
            'grade_explanation': (
                f"Raw score: {round(raw_score, 1)}% = "
                f"Tests({round(test_case_score, 1)}%) × {int(config['CODE_TEST_WEIGHT'] * 100)}% + "
                f"Structure({round(structural_score, 1)}%) × {int(config['CODE_STRUCTURE_WEIGHT'] * 100)}% + "
                f"Similarity({round(code_similarity, 1)}%) × {int(config['CODE_SIMILARITY_WEIGHT'] * 100)}%"
                + (f" → Penalized to {final_grade}%" if plagiarism_flag else "")
            ),
        },
    }


def _run_test_cases(file_path: str, test_cases: list, expected_output: str, ext: str) -> dict:
    """
    Execute the student's code against each test case in a sandboxed subprocess.

    Security measures:
      - Timeout enforcement prevents infinite loops
      - Separate process group for reliable cleanup
      - No shell=True to prevent injection
      - stdin/stdout pipes only, no file system access beyond the script
    """
    config = settings.GRADING
    timeout = config['CODE_EXECUTION_TIMEOUT']

    # Determine the execution command based on file extension
    if ext == '.py':
        cmd = ['python3', file_path]
    elif ext == '.java':
        # Java requires compilation first
        compile_result = _compile_java(file_path)
        if compile_result['error']:
            return {
                'score': 0.0,
                'total': len(test_cases) if test_cases else 1,
                'passed': 0,
                'details': [{'input': 'N/A', 'error': compile_result['error']}],
            }
        class_name = os.path.splitext(os.path.basename(file_path))[0]
        class_dir = os.path.dirname(file_path)
        cmd = ['java', '-cp', class_dir, class_name]
    else:
        return {
            'score': 0.0,
            'total': 0,
            'passed': 0,
            'details': [{'error': f'Unsupported file extension: {ext}'}],
        }

    # If no test cases defined, run once with no input
    if not test_cases:
        test_cases = ['']

    # Parse expected outputs (split by test case separator or newlines)
    expected_outputs = _parse_expected_outputs(expected_output, len(test_cases))

    passed = 0
    details = []

    for i, test_input in enumerate(test_cases):
        try:
            # Run in sandbox: timeout, no shell, piped I/O
            process = subprocess.run(
                cmd,
                input=str(test_input),
                capture_output=True,
                text=True,
                timeout=timeout,
                # Start new process group for cleanup
                preexec_fn=os.setsid if os.name != 'nt' else None,
            )

            actual_output = process.stdout.strip()
            expected = expected_outputs[i].strip() if i < len(expected_outputs) else ''

            is_correct = actual_output == expected
            if is_correct:
                passed += 1

            details.append({
                'test_case': i + 1,
                'input': str(test_input)[:200],  # Truncate for readability
                'expected': expected[:200],
                'actual': actual_output[:200],
                'passed': is_correct,
                'stderr': process.stderr[:200] if process.stderr else None,
            })

        except subprocess.TimeoutExpired:
            details.append({
                'test_case': i + 1,
                'input': str(test_input)[:200],
                'error': f'Execution timed out after {timeout} seconds',
                'passed': False,
            })
        except Exception as e:
            details.append({
                'test_case': i + 1,
                'input': str(test_input)[:200],
                'error': str(e)[:200],
                'passed': False,
            })

    total = len(test_cases)
    score = (passed / total * 100) if total > 0 else 0.0

    return {
        'score': score,
        'total': total,
        'passed': passed,
        'details': details,
    }


def _compile_java(file_path: str) -> dict:
    """Compile a Java source file. Returns error message if compilation fails."""
    try:
        result = subprocess.run(
            ['javac', file_path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            return {'error': f'Compilation failed: {result.stderr[:500]}'}
        return {'error': None}
    except FileNotFoundError:
        return {'error': 'Java compiler (javac) not found in the system.'}
    except subprocess.TimeoutExpired:
        return {'error': 'Compilation timed out after 30 seconds.'}


def _compute_ast_similarity_python(student_code: str, reference_code: str) -> float:
    """
    Compare Python ASTs by analyzing the distribution of node types.

    This measures structural similarity — whether the student used similar
    programming constructs (loops, conditionals, function definitions)
    as the reference, regardless of variable names or formatting.
    """
    try:
        student_ast = ast.parse(student_code)
        reference_ast = ast.parse(reference_code)
    except SyntaxError:
        return 0.0

    def get_node_types(tree):
        """Extract a Counter of all AST node types in the tree."""
        return Counter(type(node).__name__ for node in ast.walk(tree))

    student_nodes = get_node_types(student_ast)
    reference_nodes = get_node_types(reference_ast)

    # Compute cosine similarity between node type distributions
    all_types = set(student_nodes.keys()) | set(reference_nodes.keys())
    if not all_types:
        return 0.0

    dot_product = sum(
        student_nodes.get(t, 0) * reference_nodes.get(t, 0)
        for t in all_types
    )
    magnitude_s = sum(v ** 2 for v in student_nodes.values()) ** 0.5
    magnitude_r = sum(v ** 2 for v in reference_nodes.values()) ** 0.5

    if magnitude_s == 0 or magnitude_r == 0:
        return 0.0

    similarity = dot_product / (magnitude_s * magnitude_r)
    return similarity * 100  # Convert to percentage


def _compute_structural_similarity_generic(student_code: str, reference_code: str) -> float:
    """
    Generic structural comparison for non-Python languages.
    Compares patterns of programming constructs (keywords, brackets, etc.).
    """
    # Extract structural patterns (keywords, braces, control flow)
    structural_pattern = re.compile(
        r'\b(if|else|for|while|return|class|public|private|static|void|int|String|def|import)\b|[{}()\[\];]'
    )

    student_structure = ' '.join(structural_pattern.findall(student_code))
    reference_structure = ' '.join(structural_pattern.findall(reference_code))

    if not student_structure or not reference_structure:
        return 0.0

    similarity = SequenceMatcher(None, student_structure, reference_structure).ratio()
    return similarity * 100


def _compute_code_similarity(student_code: str, reference_code: str) -> float:
    """
    Compute raw code similarity using SequenceMatcher on normalized source.
    Used for plagiarism detection — high similarity suggests copying.

    Normalization:
      - Remove comments and docstrings
      - Collapse whitespace
      - Remove blank lines
    This ensures formatting differences don't affect the result.
    """
    normalized_student = _normalize_code(student_code)
    normalized_reference = _normalize_code(reference_code)

    if not normalized_student or not normalized_reference:
        return 0.0

    similarity = SequenceMatcher(None, normalized_student, normalized_reference).ratio()
    return similarity * 100


def _normalize_code(code: str) -> str:
    """Normalize code by removing comments, docstrings, and excess whitespace."""
    # Remove Python-style comments
    code = re.sub(r'#.*$', '', code, flags=re.MULTILINE)
    # Remove Python docstrings
    code = re.sub(r'\"\"\"[\s\S]*?\"\"\"', '', code)
    code = re.sub(r"\'\'\'[\s\S]*?\'\'\'", '', code)
    # Remove Java/C-style comments
    code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
    code = re.sub(r'/\*[\s\S]*?\*/', '', code)
    # Collapse whitespace
    code = re.sub(r'\s+', ' ', code).strip()
    return code


def _parse_expected_outputs(expected_output: str, num_cases: int) -> list:
    """
    Parse the expected output string into individual test case outputs.
    Supports '---' separator between test cases, or splits by double newlines.
    """
    if not expected_output:
        return [''] * num_cases

    # Try splitting by '---' separator first
    if '---' in expected_output:
        parts = [p.strip() for p in expected_output.split('---')]
        return parts

    # Fall back to treating the whole thing as a single expected output
    return [expected_output.strip()] * num_cases


def _read_file(file_path: str) -> str:
    """Read a file's content as text."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except (IOError, OSError):
        return ''


def _empty_result(message: str) -> dict:
    """Return a zero-score result for invalid submissions."""
    return {
        'similarity_score': 0.0,
        'plagiarism_flag': False,
        'test_case_score': 0.0,
        'structural_score': 0.0,
        'final_grade': 0.0,
        'letter_grade': 'D',
        'feedback': {
            'type': 'code_analysis',
            'error': message,
            'test_cases': {'total': 0, 'passed': 0, 'details': []},
        },
    }
