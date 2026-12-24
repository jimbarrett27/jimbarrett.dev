import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { TapestryIndex, TapestryPanel } from '../models/tapestry.interface';

/**
 * Reads the news-tapestry panels straight from the public Bunny storage the
 * tapestry job writes to (cross-origin, no credentials). The storage layout
 * is the contract; see `tapestry.interface.ts`.
 */
@Injectable({ providedIn: 'root' })
export class TapestryService {
  private http = inject(HttpClient);
  private base = environment.tapestryBucketBase;

  /** The manifest: geometry + the list of available panel dates.
   *
   *  Cache-busted: the manifest is rewritten daily (a new date is appended), so a
   *  copy cached by the browser would hide the new panel. The CDN ignores the query
   *  string and may still serve a copy a few minutes old. */
  getIndex(): Observable<TapestryIndex> {
    return this.http.get<TapestryIndex>(`${this.base}/index.json?t=${Date.now()}`);
  }

  /** One day's panel (stories + SVG), keyed by date (YYYY-MM-DD). Panels are
   *  immutable once written, so these stay cacheable (no cache-buster). */
  getPanel(date: string): Observable<TapestryPanel> {
    return this.http.get<TapestryPanel>(`${this.base}/panels/${date}.json`);
  }
}
