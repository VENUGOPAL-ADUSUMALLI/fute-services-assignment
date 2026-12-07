import client from "./client.js";

export const authApi = {
  login: (email, password) => client.post("/auth/login/", { email, password }).then((r) => r.data),
  logout: (refresh) => client.post("/auth/logout/", { refresh }),
  me: () => client.get("/auth/me/").then((r) => r.data),
};

export const projectsApi = {
  list: () => client.get("/projects/").then((r) => r.data),
  create: (name, description) => client.post("/projects/", { name, description }).then((r) => r.data),
  get: (id) => client.get(`/projects/${id}/`).then((r) => r.data),
  documents: (id) => client.get(`/projects/${id}/documents/`).then((r) => r.data),
  upload: (id, file, versionNumber) => {
    const form = new FormData();
    form.append("file", file);
    if (versionNumber) form.append("version_number", versionNumber);
    return client.post(`/projects/${id}/documents/`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
  },
  comparisons: (id) => client.get(`/projects/${id}/comparisons/`).then((r) => r.data),
  compare: (id, oldDocument, newDocument) =>
    client.post(`/projects/${id}/comparisons/`, { old_document: oldDocument, new_document: newDocument }).then((r) => r.data),
};

export const comparisonsApi = {
  get: (id) => client.get(`/comparisons/${id}/`).then((r) => r.data),
  retry: (id) => client.post(`/comparisons/${id}/retry/`).then((r) => r.data),
};

export const changesApi = {
  list: (params) => client.get("/changes/", { params }).then((r) => r.data),
  get: (id) => client.get(`/changes/${id}/`).then((r) => r.data),
  approved: (params) => client.get("/changes/approved/", { params }).then((r) => r.data),
  approve: (id, comment) => client.post(`/changes/${id}/approve/`, { comment }).then((r) => r.data),
  reject: (id, comment) => client.post(`/changes/${id}/reject/`, { comment }).then((r) => r.data),
};

export const alertsApi = {
  list: (params) => client.get("/alerts/", { params }).then((r) => r.data),
  markRead: (id) => client.patch(`/alerts/${id}/read/`).then((r) => r.data),
};
