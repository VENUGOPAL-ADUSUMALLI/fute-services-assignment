export const ROLE_HOME = { DESIGNER: "/designer", REVIEWER: "/review", MARKETING: "/feed", SALES: "/feed" };
export const homeForRole = (role) => ROLE_HOME[role] || "/login";
