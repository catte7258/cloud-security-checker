"""
Analyze LLM vs mechanical comparison across multiple tasks and suggest rule optimizations.
Usage: python manage.py optimize_rules [--all] [--task-id <id>] [--apply]
"""
from django.core.management.base import BaseCommand
from checker.models import CheckTask, CheckResult
from checker.engine.comparator import compare_results, aggregate_comparisons
from checker.engine.optimizer import generate_optimization, load_rule_definition, apply_rule_optimization
import json, yaml
from pathlib import Path


class Command(BaseCommand):
    help = 'Analyze comparison data and generate/suggest rule optimizations'

    def add_arguments(self, parser):
        parser.add_argument('--task-id', type=str, help='Analyze a specific task')
        parser.add_argument('--all', action='store_true', help='Analyze all completed tasks')
        parser.add_argument('--apply', action='store_true', help='Apply suggested optimizations to rule files')
        parser.add_argument('--output', type=str, default='rule_suggestions.yaml',
                          help='Output file for suggestions')

    def handle(self, *args, **options):
        task_id = options.get('task_id')
        analyze_all = options.get('all')
        apply_changes = options.get('apply')

        if task_id:
            task = CheckTask.objects.get(id=task_id)
            self._analyze_single(task, apply_changes)
        elif analyze_all:
            tasks = CheckTask.objects.filter(status='completed')
            self._analyze_batch(tasks, apply_changes, options['output'])
        else:
            # Analyze the most recent completed task
            task = CheckTask.objects.filter(status='completed').first()
            if task:
                self._analyze_single(task, apply_changes)
            else:
                self.stdout.write('No completed tasks found.')

    def _analyze_single(self, task, apply_changes):
        """Analyze comparison for a single task."""
        self.stdout.write(f'Analyzing task: {task.id} ({task.get_device_type_display()})')

        mech_results = list(task.results.filter(
            analysis_type='mechanical'
        ).values())
        llm_results = list(task.results.filter(
            analysis_type='llm'
        ).values())

        if not mech_results or not llm_results:
            self.stdout.write('Missing one set of results — run dual-mode check first.')
            return

        comparison = compare_results(mech_results, llm_results)
        self._print_summary(comparison)
        self._process_suggestions(task, comparison, apply_changes)

    def _analyze_batch(self, tasks, apply_changes, output_file):
        """Analyze comparisons across multiple tasks."""
        self.stdout.write(f'Analyzing {tasks.count()} tasks...')
        all_comparisons = []

        for task in tasks:
            mech_results = list(task.results.filter(analysis_type='mechanical').values())
            llm_results = list(task.results.filter(analysis_type='llm').values())
            if mech_results and llm_results:
                comp = compare_results(mech_results, llm_results)
                all_comparisons.append(comp)

        if not all_comparisons:
            self.stdout.write('No tasks with dual results found.')
            return

        aggregated = aggregate_comparisons(all_comparisons)
        self.stdout.write(f'\nAggregated across {aggregated["total_tasks"]} tasks:')
        self.stdout.write(f'Critical rules (discrepancy >= 2 times):')
        for rule in aggregated['critical_rules']:
            self.stdout.write(f'  {rule["rule_id"]}: llm_stricter={rule["llm_stricter_count"]}, '
                            f'mech_stricter={rule["mech_stricter_count"]}, '
                            f'rate={rule["discrepancy_rate"]}%')

        # Save to file
        output_path = Path(output_file)
        output_path.write_text(yaml.dump(aggregated, allow_unicode=True), encoding='utf-8')
        self.stdout.write(f'\nSaved to: {output_path}')

    def _print_summary(self, comparison):
        """Print comparison summary."""
        s = comparison['summary']
        total = comparison['total_rules']
        self.stdout.write(f'\n  Total rules: {total}')
        self.stdout.write(f'  Agree pass: {s.get("agree_pass", 0)}')
        self.stdout.write(f'  Agree fail: {s.get("agree_fail", 0)}')
        self.stdout.write(f'  LLM stricter (漏报): {s.get("llm_stricter", 0)}')
        self.stdout.write(f'  Mech stricter (误报): {s.get("mech_stricter", 0)}')

    def _process_suggestions(self, task, comparison, apply_changes):
        """Generate and optionally apply optimization suggestions."""
        discrepancies = [c for c in comparison['comparisons']
                        if c['result'] in ('llm_stricter', 'mech_stricter')]

        if not discrepancies:
            self.stdout.write('\nNo discrepancies — all rules agree. No optimization needed.')
            return

        self.stdout.write(f'\n--- {len(discrepancies)} discrepancies found ---')

        for item in discrepancies:
            rule_def = load_rule_definition(task.device_type, item['rule_id'])
            self.stdout.write(f'\n  Rule: {item["rule_id"]} ({item["result"]})')
            self.stdout.write(f'  LLM hint: {item["optimization_hint"][:120]}')

            # Generate LLM-based optimization
            optimization = generate_optimization(item, rule_def)
            self.stdout.write(f'  Action: {optimization.get("action")}')
            self.stdout.write(f'  Reason: {optimization.get("reason", "")[:100]}')
            self.stdout.write(f'  Confidence: {optimization.get("confidence")}')

            if apply_changes and optimization.get('action') != 'no_change':
                result = apply_rule_optimization(
                    task.device_type, item['rule_id'], optimization,
                    dry_run=False,
                )
                if result['success']:
                    self.stdout.write(f'  APPLIED: backup at {result.get("backup", "")}')
                else:
                    self.stdout.write(f'  FAILED: {result.get("error", "")}')
