// Ambient type declarations for fixture validation and test runners
declare var process: { env: Record<string, string | undefined> };

declare namespace JSX {
  interface IntrinsicElements {
    [elemName: string]: any;
  }
}

declare module "@playwright/test" {
  export const test: any;
  export const expect: any;
  export function defineConfig(config: any): any;
  export const devices: Record<string, any>;
}

declare module "react/jsx-runtime" {
  export const jsx: any;
  export const jsxs: any;
  export const Fragment: any;
}

declare module "node:test" {
  export default function test(name: string, fn: () => void | Promise<void>): void;
}

declare module "node:assert/strict" {
  export function equal(actual: any, expected: any, message?: string): void;
  export function notEqual(actual: any, expected: any, message?: string): void;
  export function ok(value: any, message?: string): void;
  export function match(value: string, regex: RegExp, message?: string): void;
  export function throws(block: () => any, error?: any, message?: string): void;
  const assert: {
    equal(actual: any, expected: any, message?: string): void;
    notEqual(actual: any, expected: any, message?: string): void;
    ok(value: any, message?: string): void;
    match(value: string, regex: RegExp, message?: string): void;
    throws(block: () => any, error?: any, message?: string): void;
  };
  export default assert;
}

declare module "node:fs" {
  export function readFileSync(path: string, encoding: string): string;
  const fs: {
    readFileSync(path: string, encoding: string): string;
  };
  export default fs;
}

declare module "node:path" {
  export function join(...paths: string[]): string;
  export function dirname(path: string): string;
  const path: {
    join(...paths: string[]): string;
    dirname(path: string): string;
  };
  export default path;
}

declare module "node:url" {
  export function fileURLToPath(url: string): string;
}

declare module "react" {
  export type ReactNode = any;
  export function createContext<T>(defaultValue: T): any;
  export function useContext<T>(context: any): T;
  export function useState<T>(initialState: T | (() => T)): [T, (action: T | ((prev: T) => T)) => void];
  export function useEffect(effect: () => void | (() => void), deps?: readonly any[]): void;
  export function useCallback<T extends (...args: any[]) => any>(callback: T, deps: readonly any[]): T;
  export function useReducer<R extends (...args: any[]) => any>(reducer: R, initialArg: any): [any, (action: any) => void];
  export function useRef<T>(initialValue: T): { current: T };
  export function useSyncExternalStore<Snapshot>(
    subscribe: (onStoreChange: () => void) => () => void,
    getSnapshot: () => Snapshot,
    getServerSnapshot?: () => Snapshot
  ): Snapshot;
  const React: any;
  export default React;
}

declare module "framer-motion" {
  export const motion: any;
  export const AnimatePresence: any;
  export const MotionConfig: any;
  export function useReducedMotion(): boolean;
}

declare module "react-dom" {
  export function createPortal(children: any, container: any): any;
}
