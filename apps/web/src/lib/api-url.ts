const NEST_API_URL = import.meta.env.VITE_API_URL;
const PYTHON_API_URL = import.meta.env.VITE_API_PY_URL;

// Routes already moved to the Python API; everything else stays on NestJS.
const PYTHON_ROUTES: RegExp[] = [
  /^GET \/me$/,
  /^GET \/data-room$/,
  /^GET \/nodes$/,
  /^GET \/nodes\/[^/]+\/breadcrumb$/,
  /^GET \/nodes\/child-stats$/,
  /^GET \/nodes\/[^/]+\/subtree-stats$/,
  /^POST \/folders$/,
  /^PATCH \/nodes\/[^/]+$/,
  /^DELETE \/nodes\/[^/]+$/,
];

export function getApiUrl(path: string, method = "GET"): string {
  const route = `${method} ${path.split("?")[0]}`;
  const isOnPython = PYTHON_ROUTES.some((pattern) => pattern.test(route));
  return `${isOnPython ? PYTHON_API_URL : NEST_API_URL}${path}`;
}
