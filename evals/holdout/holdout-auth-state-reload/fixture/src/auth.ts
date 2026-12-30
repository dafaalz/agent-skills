export interface SessionState {
  user: string | null;
  token: string | null;
}

const state: SessionState = {
  user: null,
  token: localStorage.getItem("auth_token"),
};

export async function refreshSession(): Promise<SessionState> {
  try {
    const res = await fetch("/api/me", {
      headers: state.token ? { Authorization: `Bearer ${state.token}` } : {},
    });
    if (res.status === 401) {
      state.user = null;
      return state;
    }
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = await res.json();
    state.user = data.user;
    return state;
  } catch {
    return state;
  }
}
