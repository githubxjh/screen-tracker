export function deriveCollectorStatus(statusPayload) {
  if (!statusPayload) {
    return {
      kind: "unknown",
      label: "采集状态未知",
      className: "status-pill is-unknown",
    };
  }

  if (!statusPayload.daemon_running) {
    return {
      kind: "idle",
      label: "服务未启动",
      className: "status-pill is-idle",
    };
  }
  
  if (statusPayload.shutdown_requested) {
     return { kind: "unknown", label: "准备退出", className: "status-pill is-unknown" };
  }

  if (statusPayload.is_collecting) {
    return {
      kind: "running",
      label: "采集中",
      className: "status-pill is-running",
    };
  }

  return {
    kind: "paused",
    label: "采集已暂停",
    className: "status-pill is-idle",
  };
}
