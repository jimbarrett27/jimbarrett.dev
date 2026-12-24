/**
 * Development environment. Replaced at build time for production
 * (see environment.prod.ts + angular.json fileReplacements).
 */
export const environment = {
  production: false,
  // Public Bunny storage the tapestry job writes to. Same URL in dev
  // and prod: the objects are public-read and the bucket allows cross-origin GET.
  tapestryBucketBase: 'https://files.jimbarrett.dev/tapestry',
};
