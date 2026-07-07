"""Shared enum constants for node and task identifiers."""

from enum import StrEnum


class NodeName(StrEnum):
    """Graph node names used for workflow routing."""

    WIKI = "wiki_node"
    CODE = "code_node"
    FINAL = "final_node"
    DEFDEV = "devdef_node"
    WEB = "web_node"
    WEB_DOWNLOAD = "web_download_node"
    BRAIN = "brain_node"
    RESEARCH_PLANNER = "reserach_planner_node"
    RESEARCH_EXE = "reserach_exe_node"
    RESEARCH_EVAL = "reserach_eval_node"
    DEFDEV_ALLSITE = "devdef_node_site"
    REQU = "requ_node"
    IMPLEMENTATION_PLAN = "implementation_plan_node"
    IMPLEMENTATION_TASK = "implementation_task_node"
    PAPERLESS_EXTRACT = "paperless_extract_node"
    PAPERLESS_UPLOAD = "paperless_upload_node"
    INVOICE_EXTRACT = "invoice_extract_node"
    INVOICE_GENERATE = "invoice_generate_node"
    FIN_TRANSFER_EXTRACT = "fin_transfer_extract_node"
    FIN_TRANSFER_EXECUTE = "fin_transfer_execute_node"


class TaskName(StrEnum):
    """Task keys used to store task state in ``AgentState.tasks``."""

    WIKI = "wiki_task"
    CODE = "code_task"
    DEFDEV = "devdef_task"
    DEFDEV_ALLSITE = "devdef_task_site"
    FINAL = "final_task"
    WEB = "web_task"
    WEB_DOWNLOAD = "web_download_task"
    RESEARCH_PLANNER = "reserach_planner_task"
    RESEARCH_EXE = "reserach_exe_task"
    RESEARCH_EVAL = "reserach_eval_task"
    REQU = "requ_task"
    IMPLEMENTATION_PLAN = "implementation_plan_task"
    IMPLEMENTATION_TASK = "implementation_task_task"
    PAPERLESS_EXTRACT = "paperless_extract_task"
    PAPERLESS_UPLOAD = "paperless_upload_task"
    INVOICE_EXTRACT = "invoice_extract_task"
    INVOICE_GENERATE = "invoice_generate_task"
    FIN_TRANSFER_EXTRACT = "fin_transfer_extract_task"
    FIN_TRANSFER_EXECUTE = "fin_transfer_execute_task"
