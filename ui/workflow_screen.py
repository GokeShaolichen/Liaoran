# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
Backward compatibility entry for WorkflowScreen.
The implementation has been split into ui/workflow/ package.
"""

# Re-export from the new package location for backward compatibility
from ui.workflow.workflow_screen import WorkflowScreen
from ui.workflow.shared import ImportWorker, GenerationWorker, StepIndicator

__all__ = ['WorkflowScreen', 'ImportWorker', 'GenerationWorker', 'StepIndicator']
