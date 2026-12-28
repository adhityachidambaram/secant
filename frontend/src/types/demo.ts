// What demo/web.py answers.

export interface DemoFault {
  id: string;
  group: string;
  title: string;
  what: string;
}

export interface Demo {
  company: string;
  history: { day: string; report: number; ledger: number }[];
  faults: DemoFault[];
  servers: DemoServers;
}

export interface DemoServers {
  now: string | null;
  faults: { id: string; title: string; what: string; culprit: string }[];
}

export interface DemoRun {
  run_id: number;
  title: string;
  what: string;
}

export interface DemoCheck {
  case: string;
  title: string;
  what: string;
  expected: string[];
  said: string[] | null;
  done: boolean;
  right: boolean | null;
  partly: boolean | null;
}
