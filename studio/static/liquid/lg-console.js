var cx = Object.defineProperty;
var ux = (r, o, s) => o in r ? cx(r, o, { enumerable: !0, configurable: !0, writable: !0, value: s }) : r[o] = s;
var Bp = (r, o, s) => ux(r, typeof o != "symbol" ? o + "" : o, s);
var gd = { exports: {} }, ar = {};
var kp;
function dx() {
  if (kp) return ar;
  kp = 1;
  var r = /* @__PURE__ */ Symbol.for("react.transitional.element"), o = /* @__PURE__ */ Symbol.for("react.fragment");
  function s(c, u, f) {
    var m = null;
    if (f !== void 0 && (m = "" + f), u.key !== void 0 && (m = "" + u.key), "key" in u) {
      f = {};
      for (var v in u)
        v !== "key" && (f[v] = u[v]);
    } else f = u;
    return u = f.ref, {
      $$typeof: r,
      type: c,
      key: m,
      ref: u !== void 0 ? u : null,
      props: f
    };
  }
  return ar.Fragment = o, ar.jsx = s, ar.jsxs = s, ar;
}
var qp;
function fx() {
  return qp || (qp = 1, gd.exports = dx()), gd.exports;
}
var g = fx(), hd = { exports: {} }, Ee = {};
var Gp;
function gx() {
  if (Gp) return Ee;
  Gp = 1;
  var r = /* @__PURE__ */ Symbol.for("react.transitional.element"), o = /* @__PURE__ */ Symbol.for("react.portal"), s = /* @__PURE__ */ Symbol.for("react.fragment"), c = /* @__PURE__ */ Symbol.for("react.strict_mode"), u = /* @__PURE__ */ Symbol.for("react.profiler"), f = /* @__PURE__ */ Symbol.for("react.consumer"), m = /* @__PURE__ */ Symbol.for("react.context"), v = /* @__PURE__ */ Symbol.for("react.forward_ref"), h = /* @__PURE__ */ Symbol.for("react.suspense"), y = /* @__PURE__ */ Symbol.for("react.memo"), w = /* @__PURE__ */ Symbol.for("react.lazy"), p = /* @__PURE__ */ Symbol.for("react.activity"), x = /* @__PURE__ */ Symbol.for("react.view_transition"), S = Symbol.iterator;
  function E(T) {
    return T === null || typeof T != "object" ? null : (T = S && T[S] || T["@@iterator"], typeof T == "function" ? T : null);
  }
  var R = {
    isMounted: function() {
      return !1;
    },
    enqueueForceUpdate: function() {
    },
    enqueueReplaceState: function() {
    },
    enqueueSetState: function() {
    }
  }, z = Object.assign, L = {};
  function V(T, F, ae) {
    this.props = T, this.context = F, this.refs = L, this.updater = ae || R;
  }
  V.prototype.isReactComponent = {}, V.prototype.setState = function(T, F) {
    if (typeof T != "object" && typeof T != "function" && T != null)
      throw Error(
        "takes an object of state variables to update or a function which returns an object of state variables."
      );
    this.updater.enqueueSetState(this, T, F, "setState");
  }, V.prototype.forceUpdate = function(T) {
    this.updater.enqueueForceUpdate(this, T, "forceUpdate");
  };
  function $() {
  }
  $.prototype = V.prototype;
  function O(T, F, ae) {
    this.props = T, this.context = F, this.refs = L, this.updater = ae || R;
  }
  var U = O.prototype = new $();
  U.constructor = O, z(U, V.prototype), U.isPureReactComponent = !0;
  var C = Array.isArray;
  function _() {
  }
  var j = { H: null, A: null, T: null, S: null }, J = Object.prototype.hasOwnProperty;
  function Y(T, F, ae) {
    var re = ae.ref;
    return {
      $$typeof: r,
      type: T,
      key: F,
      ref: re !== void 0 ? re : null,
      props: ae
    };
  }
  function le(T, F) {
    return Y(T.type, F, T.props);
  }
  function P(T) {
    return typeof T == "object" && T !== null && T.$$typeof === r;
  }
  function de(T) {
    var F = { "=": "=0", ":": "=2" };
    return "$" + T.replace(/[=:]/g, function(ae) {
      return F[ae];
    });
  }
  var me = /\/+/g;
  function se(T, F) {
    return typeof T == "object" && T !== null && T.key != null ? de("" + T.key) : F.toString(36);
  }
  function ne(T) {
    switch (T.status) {
      case "fulfilled":
        return T.value;
      case "rejected":
        throw T.reason;
      default:
        switch (typeof T.status == "string" ? T.then(_, _) : (T.status = "pending", T.then(
          function(F) {
            T.status === "pending" && (T.status = "fulfilled", T.value = F);
          },
          function(F) {
            T.status === "pending" && (T.status = "rejected", T.reason = F);
          }
        )), T.status) {
          case "fulfilled":
            return T.value;
          case "rejected":
            throw T.reason;
        }
    }
    throw T;
  }
  function X(T, F, ae, re, he) {
    var K = typeof T;
    (K === "undefined" || K === "boolean") && (T = null);
    var oe = !1;
    if (T === null) oe = !0;
    else
      switch (K) {
        case "bigint":
        case "string":
        case "number":
          oe = !0;
          break;
        case "object":
          switch (T.$$typeof) {
            case r:
            case o:
              oe = !0;
              break;
            case w:
              return oe = T._init, X(
                oe(T._payload),
                F,
                ae,
                re,
                he
              );
          }
      }
    if (oe)
      return he = he(T), oe = re === "" ? "." + se(T, 0) : re, C(he) ? (ae = "", oe != null && (ae = oe.replace(me, "$&/") + "/"), X(he, F, ae, "", function(xe) {
        return xe;
      })) : he != null && (P(he) && (he = le(
        he,
        ae + (he.key == null || T && T.key === he.key ? "" : ("" + he.key).replace(
          me,
          "$&/"
        ) + "/") + oe
      )), F.push(he)), 1;
    oe = 0;
    var W = re === "" ? "." : re + ":";
    if (C(T))
      for (var ce = 0; ce < T.length; ce++)
        re = T[ce], K = W + se(re, ce), oe += X(
          re,
          F,
          ae,
          K,
          he
        );
    else if (ce = E(T), typeof ce == "function")
      for (T = ce.call(T), ce = 0; !(re = T.next()).done; )
        re = re.value, K = W + se(re, ce++), oe += X(
          re,
          F,
          ae,
          K,
          he
        );
    else if (K === "object") {
      if (typeof T.then == "function")
        return X(
          ne(T),
          F,
          ae,
          re,
          he
        );
      throw F = String(T), Error(
        "Objects are not valid as a React child (found: " + (F === "[object Object]" ? "object with keys {" + Object.keys(T).join(", ") + "}" : F) + "). If you meant to render a collection of children, use an array instead."
      );
    }
    return oe;
  }
  function ie(T, F, ae) {
    if (T == null) return T;
    var re = [], he = 0;
    return X(T, re, "", "", function(K) {
      return F.call(ae, K, he++);
    }), re;
  }
  function Z(T) {
    if (T._status === -1) {
      var F = T._result, ae = F();
      ae.then(
        function(re) {
          (T._status === 0 || T._status === -1) && (T._status = 1, T._result = re, ae.status === void 0 && (ae.status = "fulfilled", ae.value = re));
        },
        function(re) {
          (T._status === 0 || T._status === -1) && (T._status = 2, T._result = re, ae.status === void 0 && (ae.status = "rejected", ae.reason = re));
        }
      ), T._status === -1 && (T._status = 0, T._result = ae);
    }
    if (T._status === 1) return T._result.default;
    throw T._result;
  }
  var ge = typeof reportError == "function" ? reportError : function(T) {
    if (typeof window == "object" && typeof window.ErrorEvent == "function") {
      var F = new window.ErrorEvent("error", {
        bubbles: !0,
        cancelable: !0,
        message: typeof T == "object" && T !== null && typeof T.message == "string" ? String(T.message) : String(T),
        error: T
      });
      if (!window.dispatchEvent(F)) return;
    } else if (typeof process == "object" && typeof process.emit == "function") {
      process.emit("uncaughtException", T);
      return;
    }
    console.error(T);
  };
  function Se(T) {
    var F = j.T, ae = {};
    ae.types = F !== null ? F.types : null, j.T = ae;
    try {
      var re = T(), he = j.S;
      he !== null && he(ae, re), typeof re == "object" && re !== null && typeof re.then == "function" && re.then(_, ge);
    } catch (K) {
      ge(K);
    } finally {
      F !== null && ae.types !== null && (F.types = ae.types), j.T = F;
    }
  }
  function be(T) {
    var F = j.T;
    if (F !== null) {
      var ae = F.types;
      ae === null ? F.types = [T] : ae.indexOf(T) === -1 && ae.push(T);
    } else Se(be.bind(null, T));
  }
  var He = {
    map: ie,
    forEach: function(T, F, ae) {
      ie(
        T,
        function() {
          F.apply(this, arguments);
        },
        ae
      );
    },
    count: function(T) {
      var F = 0;
      return ie(T, function() {
        F++;
      }), F;
    },
    toArray: function(T) {
      return ie(T, function(F) {
        return F;
      }) || [];
    },
    only: function(T) {
      if (!P(T))
        throw Error(
          "React.Children.only expected to receive a single React element child."
        );
      return T;
    }
  };
  return Ee.Activity = p, Ee.Children = He, Ee.Component = V, Ee.Fragment = s, Ee.Profiler = u, Ee.PureComponent = O, Ee.StrictMode = c, Ee.Suspense = h, Ee.ViewTransition = x, Ee.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE = j, Ee.__COMPILER_RUNTIME = {
    __proto__: null,
    c: function(T) {
      return j.H.useMemoCache(T);
    }
  }, Ee.addTransitionType = be, Ee.cache = function(T) {
    return function() {
      return T.apply(null, arguments);
    };
  }, Ee.cacheSignal = function() {
    return null;
  }, Ee.cloneElement = function(T, F, ae) {
    if (T == null)
      throw Error(
        "The argument must be a React element, but you passed " + T + "."
      );
    var re = z({}, T.props), he = T.key;
    if (F != null)
      for (K in F.key !== void 0 && (he = "" + F.key), F)
        !J.call(F, K) || K === "key" || K === "__self" || K === "__source" || K === "ref" && F.ref === void 0 || (re[K] = F[K]);
    var K = arguments.length - 2;
    if (K === 1) re.children = ae;
    else if (1 < K) {
      for (var oe = Array(K), W = 0; W < K; W++)
        oe[W] = arguments[W + 2];
      re.children = oe;
    }
    return Y(T.type, he, re);
  }, Ee.createContext = function(T) {
    return T = {
      $$typeof: m,
      _currentValue: T,
      _currentValue2: T,
      _threadCount: 0,
      Provider: null,
      Consumer: null
    }, T.Provider = T, T.Consumer = {
      $$typeof: f,
      _context: T
    }, T;
  }, Ee.createElement = function(T, F, ae) {
    var re, he = {}, K = null;
    if (F != null)
      for (re in F.key !== void 0 && (K = "" + F.key), F)
        J.call(F, re) && re !== "key" && re !== "__self" && re !== "__source" && (he[re] = F[re]);
    var oe = arguments.length - 2;
    if (oe === 1) he.children = ae;
    else if (1 < oe) {
      for (var W = Array(oe), ce = 0; ce < oe; ce++)
        W[ce] = arguments[ce + 2];
      he.children = W;
    }
    if (T && T.defaultProps)
      for (re in oe = T.defaultProps, oe)
        he[re] === void 0 && (he[re] = oe[re]);
    return Y(T, K, he);
  }, Ee.createRef = function() {
    return { current: null };
  }, Ee.forwardRef = function(T) {
    return { $$typeof: v, render: T };
  }, Ee.isValidElement = P, Ee.lazy = function(T) {
    return {
      $$typeof: w,
      _payload: { _status: -1, _result: T },
      _init: Z
    };
  }, Ee.memo = function(T, F) {
    return {
      $$typeof: y,
      type: T,
      compare: F === void 0 ? null : F
    };
  }, Ee.startTransition = Se, Ee.unstable_useCacheRefresh = function() {
    return j.H.useCacheRefresh();
  }, Ee.use = function(T) {
    return j.H.use(T);
  }, Ee.useActionState = function(T, F, ae) {
    return j.H.useActionState(T, F, ae);
  }, Ee.useCallback = function(T, F) {
    return j.H.useCallback(T, F);
  }, Ee.useContext = function(T) {
    return j.H.useContext(T);
  }, Ee.useDebugValue = function() {
  }, Ee.useDeferredValue = function(T, F) {
    return j.H.useDeferredValue(T, F);
  }, Ee.useEffect = function(T, F) {
    return j.H.useEffect(T, F);
  }, Ee.useEffectEvent = function(T) {
    return j.H.useEffectEvent(T);
  }, Ee.useId = function() {
    return j.H.useId();
  }, Ee.useImperativeHandle = function(T, F, ae) {
    return j.H.useImperativeHandle(T, F, ae);
  }, Ee.useInsertionEffect = function(T, F) {
    return j.H.useInsertionEffect(T, F);
  }, Ee.useLayoutEffect = function(T, F) {
    return j.H.useLayoutEffect(T, F);
  }, Ee.useMemo = function(T, F) {
    return j.H.useMemo(T, F);
  }, Ee.useOptimistic = function(T, F) {
    return j.H.useOptimistic(T, F);
  }, Ee.useReducer = function(T, F, ae) {
    return j.H.useReducer(T, F, ae);
  }, Ee.useRef = function(T) {
    return j.H.useRef(T);
  }, Ee.useState = function(T) {
    return j.H.useState(T);
  }, Ee.useSyncExternalStore = function(T, F, ae) {
    return j.H.useSyncExternalStore(
      T,
      F,
      ae
    );
  }, Ee.useTransition = function() {
    return j.H.useTransition();
  }, Ee.version = "19.3.1", Ee;
}
var Yp;
function lf() {
  return Yp || (Yp = 1, hd.exports = gx()), hd.exports;
}
var N = lf(), pd = { exports: {} }, nr = {}, md = { exports: {} }, vd = {};
var Xp;
function hx() {
  return Xp || (Xp = 1, (function(r) {
    function o(ne, X) {
      var ie = ne.length;
      ne.push(X);
      e: for (; 0 < ie; ) {
        var Z = ie - 1 >>> 1, ge = ne[Z];
        if (0 < u(ge, X))
          ne[Z] = X, ne[ie] = ge, ie = Z;
        else break e;
      }
    }
    function s(ne) {
      return ne.length === 0 ? null : ne[0];
    }
    function c(ne) {
      if (ne.length === 0) return null;
      var X = ne[0], ie = ne.pop();
      if (ie !== X) {
        ne[0] = ie;
        e: for (var Z = 0, ge = ne.length, Se = ge >>> 1; Z < Se; ) {
          var be = 2 * (Z + 1) - 1, He = ne[be], T = be + 1, F = ne[T];
          if (0 > u(He, ie))
            T < ge && 0 > u(F, He) ? (ne[Z] = F, ne[T] = ie, Z = T) : (ne[Z] = He, ne[be] = ie, Z = be);
          else if (T < ge && 0 > u(F, ie))
            ne[Z] = F, ne[T] = ie, Z = T;
          else break e;
        }
      }
      return X;
    }
    function u(ne, X) {
      var ie = ne.sortIndex - X.sortIndex;
      return ie !== 0 ? ie : ne.id - X.id;
    }
    if (r.unstable_now = void 0, typeof performance == "object" && typeof performance.now == "function") {
      var f = performance;
      r.unstable_now = function() {
        return f.now();
      };
    } else {
      var m = Date, v = m.now();
      r.unstable_now = function() {
        return m.now() - v;
      };
    }
    var h = [], y = [], w = 1, p = null, x = 3, S = !1, E = !1, R = !1, z = !1, L = typeof setTimeout == "function" ? setTimeout : null, V = typeof clearTimeout == "function" ? clearTimeout : null, $ = typeof setImmediate < "u" ? setImmediate : null;
    function O(ne) {
      for (var X = s(y); X !== null; ) {
        if (X.callback === null) c(y);
        else if (X.startTime <= ne)
          c(y), X.sortIndex = X.expirationTime, o(h, X);
        else break;
        X = s(y);
      }
    }
    function U(ne) {
      if (R = !1, O(ne), !E)
        if (s(h) !== null)
          E = !0, C || (C = !0, P());
        else {
          var X = s(y);
          X !== null && se(U, X.startTime - ne);
        }
    }
    var C = !1, _ = -1, j = 5, J = -1;
    function Y() {
      return z ? !0 : !(r.unstable_now() - J < j);
    }
    function le() {
      if (z = !1, C) {
        var ne = r.unstable_now();
        J = ne;
        var X = !0;
        try {
          e: {
            E = !1, R && (R = !1, V(_), _ = -1), S = !0;
            var ie = x;
            try {
              t: {
                for (O(ne), p = s(h); p !== null && !(p.expirationTime > ne && Y()); ) {
                  var Z = p.callback;
                  if (typeof Z == "function") {
                    p.callback = null, x = p.priorityLevel;
                    var ge = Z(
                      p.expirationTime <= ne
                    );
                    if (ne = r.unstable_now(), typeof ge == "function") {
                      p.callback = ge, O(ne), X = !0;
                      break t;
                    }
                    p === s(h) && c(h), O(ne);
                  } else c(h);
                  p = s(h);
                }
                if (p !== null) X = !0;
                else {
                  var Se = s(y);
                  Se !== null && se(
                    U,
                    Se.startTime - ne
                  ), X = !1;
                }
              }
              break e;
            } finally {
              p = null, x = ie, S = !1;
            }
            X = void 0;
          }
        } finally {
          X ? P() : C = !1;
        }
      }
    }
    var P;
    if (typeof $ == "function")
      P = function() {
        $(le);
      };
    else if (typeof MessageChannel < "u") {
      var de = new MessageChannel(), me = de.port2;
      de.port1.onmessage = le, P = function() {
        me.postMessage(null);
      };
    } else
      P = function() {
        L(le, 0);
      };
    function se(ne, X) {
      _ = L(function() {
        ne(r.unstable_now());
      }, X);
    }
    r.unstable_IdlePriority = 5, r.unstable_ImmediatePriority = 1, r.unstable_LowPriority = 4, r.unstable_NormalPriority = 3, r.unstable_Profiling = null, r.unstable_UserBlockingPriority = 2, r.unstable_cancelCallback = function(ne) {
      ne.callback = null;
    }, r.unstable_forceFrameRate = function(ne) {
      0 > ne || 125 < ne ? console.error(
        "forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported"
      ) : j = 0 < ne ? Math.floor(1e3 / ne) : 5;
    }, r.unstable_getCurrentPriorityLevel = function() {
      return x;
    }, r.unstable_next = function(ne) {
      switch (x) {
        case 1:
        case 2:
        case 3:
          var X = 3;
          break;
        default:
          X = x;
      }
      var ie = x;
      x = X;
      try {
        return ne();
      } finally {
        x = ie;
      }
    }, r.unstable_requestPaint = function() {
      z = !0;
    }, r.unstable_runWithPriority = function(ne, X) {
      switch (ne) {
        case 1:
        case 2:
        case 3:
        case 4:
        case 5:
          break;
        default:
          ne = 3;
      }
      var ie = x;
      x = ne;
      try {
        return X();
      } finally {
        x = ie;
      }
    }, r.unstable_scheduleCallback = function(ne, X, ie) {
      var Z = r.unstable_now();
      switch (typeof ie == "object" && ie !== null ? (ie = ie.delay, ie = typeof ie == "number" && 0 < ie ? Z + ie : Z) : ie = Z, ne) {
        case 1:
          var ge = -1;
          break;
        case 2:
          ge = 250;
          break;
        case 5:
          ge = 1073741823;
          break;
        case 4:
          ge = 1e4;
          break;
        default:
          ge = 5e3;
      }
      return ge = ie + ge, ne = {
        id: w++,
        callback: X,
        priorityLevel: ne,
        startTime: ie,
        expirationTime: ge,
        sortIndex: -1
      }, ie > Z ? (ne.sortIndex = ie, o(y, ne), s(h) === null && ne === s(y) && (R ? (V(_), _ = -1) : R = !0, se(U, ie - Z))) : (ne.sortIndex = ge, o(h, ne), E || S || (E = !0, C || (C = !0, P()))), ne;
    }, r.unstable_shouldYield = Y, r.unstable_wrapCallback = function(ne) {
      var X = x;
      return function() {
        var ie = x;
        x = X;
        try {
          return ne.apply(this, arguments);
        } finally {
          x = ie;
        }
      };
    };
  })(vd)), vd;
}
var Vp;
function px() {
  return Vp || (Vp = 1, md.exports = hx()), md.exports;
}
var bd = { exports: {} }, Et = {};
var $p;
function mx() {
  if ($p) return Et;
  $p = 1;
  var r = lf();
  function o(w) {
    var p = "https://react.dev/errors/" + w;
    if (1 < arguments.length) {
      p += "?args[]=" + encodeURIComponent(arguments[1]);
      for (var x = 2; x < arguments.length; x++)
        p += "&args[]=" + encodeURIComponent(arguments[x]);
    }
    return "Minified React error #" + w + "; visit " + p + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
  }
  function s() {
  }
  var c = {
    d: {
      f: s,
      r: function() {
        throw Error(o(522));
      },
      D: s,
      C: s,
      L: s,
      m: s,
      X: s,
      S: s,
      M: s
    },
    p: 0,
    findDOMNode: null
  }, u = /* @__PURE__ */ Symbol.for("react.portal"), f = /* @__PURE__ */ Symbol.for("react.recoverable"), m = /* @__PURE__ */ Symbol.for("react.optimistic_key");
  function v(w, p, x) {
    var S = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
    return {
      $$typeof: u,
      key: S == null ? null : S === m ? m : "" + S,
      children: w,
      containerInfo: p,
      implementation: x
    };
  }
  var h = r.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE;
  function y(w, p) {
    if (w === "font") return "";
    if (typeof p == "string")
      return p === "use-credentials" ? p : "";
  }
  return Et.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE = c, Et.browser = function(w) {
    return { $$typeof: f, _reason: w };
  }, Et.createPortal = function(w, p) {
    var x = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
    if (!p || p.nodeType !== 1 && p.nodeType !== 9 && p.nodeType !== 11)
      throw Error(o(299));
    return v(w, p, null, x);
  }, Et.flushSync = function(w) {
    var p = h.T, x = c.p;
    try {
      if (h.T = null, c.p = 2, w) return w();
    } finally {
      h.T = p, c.p = x, c.d.f();
    }
  }, Et.preconnect = function(w, p) {
    typeof w == "string" && (p ? (p = p.crossOrigin, p = typeof p == "string" ? p === "use-credentials" ? p : "" : void 0) : p = null, c.d.C(w, p));
  }, Et.prefetchDNS = function(w) {
    typeof w == "string" && c.d.D(w);
  }, Et.preinit = function(w, p) {
    if (typeof w == "string" && p && typeof p.as == "string") {
      var x = p.as, S = y(x, p.crossOrigin), E = typeof p.integrity == "string" ? p.integrity : void 0, R = typeof p.fetchPriority == "string" ? p.fetchPriority : void 0;
      x === "style" ? c.d.S(
        w,
        typeof p.precedence == "string" ? p.precedence : void 0,
        {
          crossOrigin: S,
          integrity: E,
          fetchPriority: R
        }
      ) : x === "script" && c.d.X(w, {
        crossOrigin: S,
        integrity: E,
        fetchPriority: R,
        nonce: typeof p.nonce == "string" ? p.nonce : void 0
      });
    }
  }, Et.preinitModule = function(w, p) {
    if (typeof w == "string")
      if (typeof p == "object" && p !== null) {
        if (p.as == null || p.as === "script") {
          var x = y(
            p.as,
            p.crossOrigin
          );
          c.d.M(w, {
            crossOrigin: x,
            integrity: typeof p.integrity == "string" ? p.integrity : void 0,
            nonce: typeof p.nonce == "string" ? p.nonce : void 0,
            fetchPriority: typeof p.fetchPriority == "string" ? p.fetchPriority : void 0
          });
        }
      } else p == null && c.d.M(w);
  }, Et.preload = function(w, p) {
    if (typeof w == "string" && typeof p == "object" && p !== null && typeof p.as == "string") {
      var x = p.as, S = y(x, p.crossOrigin);
      c.d.L(w, x, {
        crossOrigin: S,
        integrity: typeof p.integrity == "string" ? p.integrity : void 0,
        nonce: typeof p.nonce == "string" ? p.nonce : void 0,
        type: typeof p.type == "string" ? p.type : void 0,
        fetchPriority: typeof p.fetchPriority == "string" ? p.fetchPriority : void 0,
        referrerPolicy: typeof p.referrerPolicy == "string" ? p.referrerPolicy : void 0,
        imageSrcSet: typeof p.imageSrcSet == "string" ? p.imageSrcSet : void 0,
        imageSizes: typeof p.imageSizes == "string" ? p.imageSizes : void 0,
        media: typeof p.media == "string" ? p.media : void 0
      });
    }
  }, Et.preloadModule = function(w, p) {
    if (typeof w == "string")
      if (p) {
        var x = y(p.as, p.crossOrigin);
        c.d.m(w, {
          as: typeof p.as == "string" && p.as !== "script" ? p.as : void 0,
          crossOrigin: x,
          integrity: typeof p.integrity == "string" ? p.integrity : void 0,
          nonce: typeof p.nonce == "string" ? p.nonce : void 0,
          fetchPriority: typeof p.fetchPriority == "string" ? p.fetchPriority : void 0
        });
      } else c.d.m(w);
  }, Et.requestFormReset = function(w) {
    c.d.r(w);
  }, Et.unstable_batchedUpdates = function(w, p) {
    return w(p);
  }, Et.useFormState = function(w, p, x) {
    return h.H.useFormState(w, p, x);
  }, Et.useFormStatus = function() {
    return h.H.useHostTransitionStatus();
  }, Et.version = "19.3.1", Et;
}
var Qp;
function Lm() {
  if (Qp) return bd.exports;
  Qp = 1;
  function r() {
    if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(r);
      } catch (o) {
        console.error(o);
      }
  }
  return r(), bd.exports = mx(), bd.exports;
}
var Zp;
function vx() {
  if (Zp) return nr;
  Zp = 1;
  var r = px(), o = lf(), s = Lm();
  function c(e) {
    var t = "https://react.dev/errors/" + e;
    if (1 < arguments.length) {
      t += "?args[]=" + encodeURIComponent(arguments[1]);
      for (var l = 2; l < arguments.length; l++)
        t += "&args[]=" + encodeURIComponent(arguments[l]);
    }
    return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
  }
  function u(e) {
    return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
  }
  function f(e) {
    for (var t = e, l = t; l && !l.alternate; )
      t = l, (t.flags & 4098) !== 0 && (e = t.return), l = t.return;
    for (; t.return; ) t = t.return;
    return t.tag === 3 ? e : null;
  }
  function m(e) {
    if (e.tag === 13) {
      var t = e.memoizedState;
      if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
    }
    return null;
  }
  function v(e) {
    if (e.tag === 31) {
      var t = e.memoizedState;
      if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
    }
    return null;
  }
  function h(e) {
    if (f(e) !== e)
      throw Error(c(188));
  }
  function y(e) {
    var t = e.alternate;
    if (!t) {
      if (t = f(e), t === null) throw Error(c(188));
      return t !== e ? null : e;
    }
    for (var l = e, a = t; ; ) {
      var n = l.return;
      if (n === null) break;
      var i = n.alternate;
      if (i === null) {
        if (a = n.return, a !== null) {
          l = a;
          continue;
        }
        break;
      }
      if (n.child === i.child) {
        for (i = n.child; i; ) {
          if (i === l) return h(n), e;
          if (i === a) return h(n), t;
          i = i.sibling;
        }
        throw Error(c(188));
      }
      if (l.return !== a.return) l = n, a = i;
      else {
        for (var d = !1, b = n.child; b; ) {
          if (b === l) {
            d = !0, l = n, a = i;
            break;
          }
          if (b === a) {
            d = !0, a = n, l = i;
            break;
          }
          b = b.sibling;
        }
        if (!d) {
          for (b = i.child; b; ) {
            if (b === l) {
              d = !0, l = i, a = n;
              break;
            }
            if (b === a) {
              d = !0, a = i, l = n;
              break;
            }
            b = b.sibling;
          }
          if (!d) throw Error(c(189));
        }
      }
      if (l.alternate !== a) throw Error(c(190));
    }
    if (l.tag !== 3) throw Error(c(188));
    return l.stateNode.current === l ? e : t;
  }
  function w(e) {
    var t = e.tag;
    if (t === 5 || t === 26 || t === 27 || t === 6) return e;
    for (e = e.child; e !== null; ) {
      if (t = w(e), t !== null) return t;
      e = e.sibling;
    }
    return null;
  }
  function p(e, t, l, a, n, i) {
    for (; e !== null; ) {
      if ((e.tag === 5 || e.tag === 27 || e.tag === 6) && l(e, a, n, i) || (e.tag !== 22 || e.memoizedState === null) && (t || e.tag !== 5 && e.tag !== 27) && p(
        e.child,
        t,
        l,
        a,
        n,
        i
      ))
        return !0;
      e = e.sibling;
    }
    return !1;
  }
  function x(e) {
    for (e = e.return; e !== null; ) {
      if (e.tag === 3 || e.tag === 5 || e.tag === 27) return e;
      e = e.return;
    }
    return null;
  }
  function S(e) {
    var t = !1;
    for (e = e.return; e !== null && (e.tag === 4 && (t = !0), !(e.tag === 3 || e.tag === 5 || e.tag === 27)); )
      e = e.return;
    return t;
  }
  function E(e) {
    var t = [null, null], l = x(e);
    return l === null || R(
      t,
      e,
      l.child,
      { foundSelf: !1 }
    ), t;
  }
  function R(e, t, l, a) {
    for (; l !== null; ) {
      if (l === t) a.foundSelf = !0;
      else if (l.tag === 5 || l.tag === 27 || l.tag === 6) {
        if (a.foundSelf) return e[1] = l, !0;
        e[0] = l;
      } else if ((l.tag !== 22 || l.memoizedState === null) && R(
        e,
        t,
        l.child,
        a
      ))
        return !0;
      l = l.sibling;
    }
    return !1;
  }
  function z(e) {
    switch (e.tag) {
      case 5:
      case 27:
      case 6:
        return e.stateNode;
      case 3:
        return e.stateNode.containerInfo;
      default:
        throw Error(c(559));
    }
  }
  var L = null, V = null;
  function $(e, t, l) {
    return e === l ? !0 : e === t ? (L = e, !0) : !1;
  }
  function O(e, t, l) {
    return e === l ? (V = e, !1) : e === t ? (V !== null && (L = e), !0) : !1;
  }
  function U(e) {
    if (e === null) return null;
    do
      e = e === null ? null : e.return;
    while (e && e.tag !== 5 && e.tag !== 27 && e.tag !== 3);
    return e || null;
  }
  function C(e, t, l) {
    for (var a = 0, n = e; n; n = l(n)) a++;
    n = 0;
    for (var i = t; i; i = l(i)) n++;
    for (; 0 < a - n; ) e = l(e), a--;
    for (; 0 < n - a; ) t = l(t), n--;
    for (; a--; ) {
      if (e === t || t !== null && e === t.alternate)
        return e;
      e = l(e), t = l(t);
    }
    return null;
  }
  var _ = Object.assign, j = /* @__PURE__ */ Symbol.for("react.element"), J = /* @__PURE__ */ Symbol.for("react.transitional.element"), Y = /* @__PURE__ */ Symbol.for("react.portal"), le = /* @__PURE__ */ Symbol.for("react.fragment"), P = /* @__PURE__ */ Symbol.for("react.strict_mode"), de = /* @__PURE__ */ Symbol.for("react.profiler"), me = /* @__PURE__ */ Symbol.for("react.consumer"), se = /* @__PURE__ */ Symbol.for("react.context"), ne = /* @__PURE__ */ Symbol.for("react.forward_ref"), X = /* @__PURE__ */ Symbol.for("react.suspense"), ie = /* @__PURE__ */ Symbol.for("react.suspense_list"), Z = /* @__PURE__ */ Symbol.for("react.memo"), ge = /* @__PURE__ */ Symbol.for("react.lazy"), Se = /* @__PURE__ */ Symbol.for("react.activity"), be = /* @__PURE__ */ Symbol.for("react.legacy_hidden"), He = /* @__PURE__ */ Symbol.for("react.memo_cache_sentinel"), T = /* @__PURE__ */ Symbol.for("react.view_transition"), F = /* @__PURE__ */ Symbol.for("react.recoverable"), ae = Symbol.iterator;
  function re(e) {
    return e === null || typeof e != "object" ? null : (e = ae && e[ae] || e["@@iterator"], typeof e == "function" ? e : null);
  }
  var he = /* @__PURE__ */ Symbol.for("react.client.reference");
  function K(e) {
    if (e == null) return null;
    if (typeof e == "function")
      return e.$$typeof === he ? null : e.displayName || e.name || null;
    if (typeof e == "string") return e;
    switch (e) {
      case le:
        return "Fragment";
      case de:
        return "Profiler";
      case P:
        return "StrictMode";
      case X:
        return "Suspense";
      case ie:
        return "SuspenseList";
      case Se:
        return "Activity";
      case T:
        return "ViewTransition";
    }
    if (typeof e == "object")
      switch (e.$$typeof) {
        case Y:
          return "Portal";
        case se:
          return e.displayName || "Context";
        case me:
          return (e._context.displayName || "Context") + ".Consumer";
        case ne:
          var t = e.render;
          return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
        case Z:
          return t = e.displayName || null, t !== null ? t : K(e.type) || "Memo";
        case ge:
          t = e._payload, e = e._init;
          try {
            return K(e(t));
          } catch {
          }
      }
    return null;
  }
  var oe = Array.isArray, W = o.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE, ce = s.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE, xe = {
    pending: !1,
    data: null,
    method: null,
    action: null
  }, A = [], I = -1;
  function ue(e) {
    return { current: e };
  }
  function ze(e) {
    0 > I || (e.current = A[I], A[I] = null, I--);
  }
  function Te(e, t) {
    I++, A[I] = e.current, e.current = t;
  }
  var lt = ue(null), mt = ue(null), _e = ue(null), Ce = ue(null);
  function at(e, t) {
    switch (Te(_e, t), Te(mt, e), Te(lt, null), t.nodeType) {
      case 9:
      case 11:
        e = (e = t.documentElement) && (e = e.namespaceURI) ? Z0(e) : 0;
        break;
      default:
        if (e = t.tagName, t = t.namespaceURI)
          t = Z0(t), e = K0(t, e);
        else
          switch (e) {
            case "svg":
              e = 1;
              break;
            case "math":
              e = 2;
              break;
            default:
              e = 0;
          }
    }
    ze(lt), Te(lt, e);
  }
  function rt() {
    ze(lt), ze(mt), ze(_e);
  }
  function Ht(e) {
    var t = e.memoizedState;
    t !== null && (Kn._currentValue = t.memoizedState, Te(Ce, e)), t = lt.current;
    var l = K0(t, e.type);
    t !== l && (Te(mt, e), Te(lt, l));
  }
  function Rl(e) {
    mt.current === e && (ze(lt), ze(mt)), Ce.current === e && (ze(Ce), Kn._currentValue = xe);
  }
  var Kl, pl;
  function Lt(e) {
    if (Kl === void 0)
      try {
        throw Error();
      } catch (l) {
        var t = l.stack.trim().match(/\n( *(at )?)/);
        Kl = t && t[1] || "", pl = -1 < l.stack.indexOf(`
    at`) ? " (<anonymous>)" : -1 < l.stack.indexOf("@") ? "@unknown:0:0" : "";
      }
    return `
` + Kl + e + pl;
  }
  var Cl = !1;
  function si(e, t) {
    if (!e || Cl) return "";
    Cl = !0;
    var l = Error.prepareStackTrace;
    Error.prepareStackTrace = void 0;
    try {
      var a = {
        DetermineComponentFrameRoot: function() {
          try {
            if (t) {
              var te = function() {
                throw Error();
              };
              if (Object.defineProperty(te.prototype, "props", {
                set: function() {
                  throw Error();
                }
              }), typeof Reflect == "object" && Reflect.construct) {
                try {
                  Reflect.construct(te, []);
                } catch (fe) {
                  var H = fe;
                }
                Reflect.construct(e, [], te);
              } else {
                try {
                  te.call();
                } catch (fe) {
                  H = fe;
                }
                te = !1;
                try {
                  var G = Object.getOwnPropertyDescriptor(
                    e.prototype,
                    "props"
                  );
                  Object.defineProperty(e.prototype, "props", {
                    configurable: !0,
                    set: function() {
                      throw Error();
                    }
                  }), te = !0, new e();
                } finally {
                  te && (G !== void 0 ? Object.defineProperty(e.prototype, "props", G) : delete e.prototype.props);
                }
              }
            } else {
              try {
                throw Error();
              } catch (fe) {
                H = fe;
              }
              (te = e()) && typeof te.catch == "function" && te.catch(function() {
              });
            }
          } catch (fe) {
            if (fe && H && typeof fe.stack == "string")
              return [fe.stack, H.stack];
          }
          return [null, null];
        }
      };
      a.DetermineComponentFrameRoot.displayName = "DetermineComponentFrameRoot";
      var n = Object.getOwnPropertyDescriptor(
        a.DetermineComponentFrameRoot,
        "name"
      );
      n && n.configurable && Object.defineProperty(
        a.DetermineComponentFrameRoot,
        "name",
        { value: "DetermineComponentFrameRoot" }
      );
      var i = a.DetermineComponentFrameRoot(), d = i[0], b = i[1];
      if (d && b) {
        var M = d.split(`
`), k = b.split(`
`);
        for (n = a = 0; a < M.length && !M[a].includes("DetermineComponentFrameRoot"); )
          a++;
        for (; n < k.length && !k[n].includes(
          "DetermineComponentFrameRoot"
        ); )
          n++;
        if (a === M.length || n === k.length)
          for (a = M.length - 1, n = k.length - 1; 1 <= a && 0 <= n && M[a] !== k[n]; )
            n--;
        for (; 1 <= a && 0 <= n; a--, n--)
          if (M[a] !== k[n]) {
            if (a !== 1 || n !== 1)
              do
                if (a--, n--, 0 > n || M[a] !== k[n]) {
                  var Q = `
` + M[a].replace(" at new ", " at ");
                  return e.displayName && Q.includes("<anonymous>") && (Q = Q.replace("<anonymous>", e.displayName)), Q;
                }
              while (1 <= a && 0 <= n);
            break;
          }
      }
    } finally {
      Cl = !1, Error.prepareStackTrace = l;
    }
    return (l = e ? e.displayName || e.name : "") ? Lt(l) : "";
  }
  function Bs(e, t) {
    switch (e.tag) {
      case 26:
      case 27:
      case 5:
        return Lt(e.type);
      case 16:
        return Lt("Lazy");
      case 13:
        return e.child !== t && t !== null ? Lt("Suspense Fallback") : Lt("Suspense");
      case 19:
        return Lt("SuspenseList");
      case 0:
      case 15:
        return si(e.type, !1);
      case 11:
        return si(e.type.render, !1);
      case 1:
        return si(e.type, !0);
      case 31:
        return Lt("Activity");
      case 30:
        return Lt("ViewTransition");
      default:
        return "";
    }
  }
  function zr(e) {
    try {
      var t = "", l = null;
      do
        t += Bs(e, l), l = e, e = e.return;
      while (e);
      return t;
    } catch (a) {
      return `
Error generating stack: ` + a.message + `
` + a.stack;
    }
  }
  var ci = Object.prototype.hasOwnProperty, on = r.unstable_scheduleCallback, ks = r.unstable_cancelCallback, hv = r.unstable_shouldYield, pv = r.unstable_requestPaint, Bt = r.unstable_now, mv = r.unstable_getCurrentPriorityLevel, mf = r.unstable_ImmediatePriority, vf = r.unstable_UserBlockingPriority, Nr = r.unstable_NormalPriority, vv = r.unstable_LowPriority, bf = r.unstable_IdlePriority, bv = r.log, yv = r.unstable_setDisableYieldValue, ui = null, kt = null;
  function Jl(e) {
    if (typeof bv == "function" && yv(e), kt && typeof kt.setStrictMode == "function")
      try {
        kt.setStrictMode(ui, e);
      } catch {
      }
  }
  var qt = Math.clz32 ? Math.clz32 : Sv, xv = Math.log, wv = Math.LN2;
  function Sv(e) {
    return e >>>= 0, e === 0 ? 32 : 31 - (xv(e) / wv | 0) | 0;
  }
  var Ar = 256, Rr = 262144, Cr = 4194304;
  function Aa(e) {
    var t = e & 42;
    if (t !== 0) return t;
    switch (e & -e) {
      case 1:
        return 1;
      case 2:
        return 2;
      case 4:
        return 4;
      case 8:
        return 8;
      case 16:
        return 16;
      case 32:
        return 32;
      case 64:
        return 64;
      case 128:
        return 128;
      case 256:
      case 512:
      case 1024:
      case 2048:
      case 4096:
      case 8192:
      case 16384:
      case 32768:
      case 65536:
      case 131072:
        return e & -e;
      case 262144:
      case 524288:
      case 1048576:
      case 2097152:
        return e & 3932160;
      case 4194304:
      case 8388608:
      case 16777216:
      case 33554432:
        return e & 62914560;
      case 67108864:
        return 67108864;
      case 134217728:
        return 134217728;
      case 268435456:
        return 268435456;
      case 536870912:
        return 536870912;
      case 1073741824:
        return 0;
      default:
        return e;
    }
  }
  function jr(e, t, l) {
    var a = e.pendingLanes;
    if (a === 0) return 0;
    var n = 0, i = e.suspendedLanes, d = e.pingedLanes;
    e = e.warmLanes;
    var b = a & 134217727;
    return b !== 0 ? (a = b & ~i, a !== 0 ? n = Aa(a) : (d &= b, d !== 0 ? n = Aa(d) : l || (l = b & ~e, l !== 0 && (n = Aa(l))))) : (b = a & ~i, b !== 0 ? n = Aa(b) : d !== 0 ? n = Aa(d) : l || (l = a & ~e, l !== 0 && (n = Aa(l)))), n === 0 ? 0 : t !== 0 && t !== n && (t & i) === 0 && (i = n & -n, l = t & -t, i >= l || i === 32 && (l & 4194048) !== 0) ? t : n;
  }
  function di(e, t) {
    return (e.pendingLanes & ~(e.suspendedLanes & ~e.pingedLanes) & t) === 0;
  }
  function yf(e, t) {
    (t & 8) !== 0 && (t |= t & 32);
    var l = e.entangledLanes;
    if (l !== 0)
      for (e = e.entanglements, l &= t; 0 < l; ) {
        var a = 31 - qt(l), n = 1 << a;
        t |= e[a], l &= ~n;
      }
    return t;
  }
  function Ev(e, t) {
    switch (e) {
      case 1:
      case 2:
      case 4:
      case 8:
      case 64:
        return t + 250;
      case 16:
      case 32:
      case 128:
      case 256:
      case 512:
      case 1024:
      case 2048:
      case 4096:
      case 8192:
      case 16384:
      case 32768:
      case 65536:
      case 131072:
      case 262144:
      case 524288:
      case 1048576:
      case 2097152:
        return t + 5e3;
      case 4194304:
      case 8388608:
      case 16777216:
      case 33554432:
        return -1;
      case 67108864:
      case 134217728:
      case 268435456:
      case 536870912:
      case 1073741824:
        return -1;
      default:
        return -1;
    }
  }
  function xf() {
    var e = Cr;
    return Cr <<= 1, (Cr & 62914560) === 0 && (Cr = 4194304), e;
  }
  function qs(e) {
    for (var t = [], l = 0; 31 > l; l++) t.push(e);
    return t;
  }
  function fi(e, t) {
    e.pendingLanes |= t, t !== 268435456 && (e.suspendedLanes = 0, e.pingedLanes = 0, e.warmLanes = 0);
  }
  function Tv(e, t, l, a, n, i) {
    var d = e.pendingLanes;
    e.pendingLanes = l, e.suspendedLanes = 0, e.pingedLanes = 0, e.warmLanes = 0, e.expiredLanes &= l, e.entangledLanes &= l, e.errorRecoveryDisabledLanes &= l, e.shellSuspendCounter = 0;
    var b = e.entanglements, M = e.expirationTimes, k = e.hiddenUpdates;
    for (l = d & ~l; 0 < l; ) {
      var Q = 31 - qt(l), te = 1 << Q;
      b[Q] = 0, M[Q] = -1;
      var H = k[Q];
      if (H !== null)
        for (k[Q] = null, Q = 0; Q < H.length; Q++) {
          var G = H[Q];
          G !== null && (G.lane &= -536870913);
        }
      l &= ~te;
    }
    a !== 0 && wf(e, a, 0), i !== 0 && n === 0 && e.tag !== 0 && (e.suspendedLanes |= i & ~(d & ~t));
  }
  function wf(e, t, l) {
    e.pendingLanes |= t, e.suspendedLanes &= ~t;
    var a = 31 - qt(t);
    e.entangledLanes |= t, e.entanglements[a] = e.entanglements[a] | 1073741824 | l & 261930;
  }
  function Sf(e, t) {
    var l = e.entangledLanes |= t;
    for (e = e.entanglements; l; ) {
      var a = 31 - qt(l), n = 1 << a;
      n & t | e[a] & t && (e[a] |= t), l &= ~n;
    }
  }
  function Ef(e, t) {
    var l = t & -t;
    return l = (l & 42) !== 0 ? 1 : Gs(l), (l & (e.suspendedLanes | t)) !== 0 ? 0 : l;
  }
  function Gs(e) {
    switch (e) {
      case 2:
        e = 1;
        break;
      case 8:
        e = 4;
        break;
      case 32:
        e = 16;
        break;
      case 256:
      case 512:
      case 1024:
      case 2048:
      case 4096:
      case 8192:
      case 16384:
      case 32768:
      case 65536:
      case 131072:
      case 262144:
      case 524288:
      case 1048576:
      case 2097152:
      case 4194304:
      case 8388608:
      case 16777216:
      case 33554432:
        e = 128;
        break;
      case 268435456:
        e = 134217728;
        break;
      default:
        e = 0;
    }
    return e;
  }
  function Ys(e) {
    return e &= -e, 2 < e ? 8 < e ? (e & 134217727) !== 0 ? 32 : 268435456 : 8 : 2;
  }
  function Tf() {
    var e = ce.p;
    return e !== 0 ? e : (e = window.event, e === void 0 ? 32 : Cp(e.type));
  }
  function _f(e, t) {
    var l = ce.p;
    try {
      return ce.p = e, t();
    } finally {
      ce.p = l;
    }
  }
  var jl = Math.random().toString(36).slice(2), vt = "__reactFiber$" + jl, Rt = "__reactProps$" + jl, sn = "__reactContainer$" + jl, Mf = "__reactEvents$" + jl, _v = "__reactListeners$" + jl, Mv = "__reactHandles$" + jl, zf = "__reactResources$" + jl, gi = "__reactMarker$" + jl, Or = "__reactLoad$" + jl;
  function Dr(e) {
    delete e[vt], delete e[Rt], delete e[_v], delete e[Mv];
  }
  function Ra(e) {
    var t;
    if (t = e[vt]) return t;
    for (var l = e.parentNode; l; ) {
      if (t = l[sn] || l[vt]) {
        if (l = t.alternate, t.child !== null || l !== null && l.child !== null)
          for (e = dp(e); e !== null; ) {
            if (l = e[vt]) return l;
            e = dp(e);
          }
        return t;
      }
      e = l, l = e.parentNode;
    }
    return null;
  }
  function cn(e) {
    if (e = e[vt] || e[sn]) {
      var t = e.tag;
      if (t === 5 || t === 6 || t === 13 || t === 31 || t === 26 || t === 27 || t === 3)
        return e;
    }
    return null;
  }
  function hi(e) {
    var t = e.tag;
    if (t === 5 || t === 26 || t === 27 || t === 6) return e.stateNode;
    throw Error(c(33));
  }
  function un(e) {
    var t = e[zf];
    return t || (t = e[zf] = { hoistableStyles: /* @__PURE__ */ new Map(), hoistableScripts: /* @__PURE__ */ new Map() }), t;
  }
  function ft(e) {
    e[gi] = !0;
  }
  function Nf(e) {
    e[Or] = void 0;
  }
  var Af = /* @__PURE__ */ new Set(), Rf = {};
  function Ca(e, t) {
    dn(e, t), dn(e + "Capture", t);
  }
  function dn(e, t) {
    for (Rf[e] = t, e = 0; e < t.length; e++)
      Af.add(t[e]);
  }
  var zv = RegExp(
    "^[:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD][:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD\\-.0-9\\u00B7\\u0300-\\u036F\\u203F-\\u2040]*$"
  ), Cf = {}, jf = {};
  function Nv(e) {
    return ci.call(jf, e) ? !0 : ci.call(Cf, e) ? !1 : zv.test(e) ? jf[e] = !0 : (Cf[e] = !0, !1);
  }
  var qe = !1;
  function Of() {
    var e = qe;
    return qe = !1, e;
  }
  function Ur(e, t, l) {
    if (Nv(t))
      if (l === null) e.removeAttribute(t);
      else {
        switch (typeof l) {
          case "undefined":
          case "function":
          case "symbol":
            e.removeAttribute(t);
            return;
          case "boolean":
            var a = t.toLowerCase().slice(0, 5);
            if (a !== "data-" && a !== "aria-") {
              e.removeAttribute(t);
              return;
            }
        }
        e.setAttribute(t, l);
      }
  }
  function Hr(e, t, l) {
    if (l === null) e.removeAttribute(t);
    else {
      switch (typeof l) {
        case "undefined":
        case "function":
        case "symbol":
        case "boolean":
          e.removeAttribute(t);
          return;
      }
      e.setAttribute(t, l);
    }
  }
  function Ol(e, t, l, a) {
    if (a === null) e.removeAttribute(l);
    else {
      switch (typeof a) {
        case "undefined":
        case "function":
        case "symbol":
        case "boolean":
          e.removeAttribute(l);
          return;
      }
      e.setAttributeNS(t, l, a);
    }
  }
  function Gt(e) {
    switch (typeof e) {
      case "bigint":
      case "boolean":
      case "number":
      case "string":
      case "undefined":
        return e;
      case "object":
        return e;
      default:
        return "";
    }
  }
  function Df(e) {
    var t = e.type;
    return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
  }
  function Av(e, t, l) {
    var a = Object.getOwnPropertyDescriptor(
      e.constructor.prototype,
      t
    );
    if (!e.hasOwnProperty(t) && typeof a < "u" && typeof a.get == "function" && typeof a.set == "function") {
      var n = a.get, i = a.set;
      return Object.defineProperty(e, t, {
        configurable: !0,
        get: function() {
          return n.call(this);
        },
        set: function(d) {
          l = "" + d, i.call(this, d);
        }
      }), Object.defineProperty(e, t, {
        enumerable: a.enumerable
      }), {
        getValue: function() {
          return l;
        },
        setValue: function(d) {
          l = "" + d;
        },
        stopTracking: function() {
          e._valueTracker = null, delete e[t];
        }
      };
    }
  }
  function Xs(e) {
    if (!e._valueTracker) {
      var t = Df(e) ? "checked" : "value";
      e._valueTracker = Av(
        e,
        t,
        "" + e[t]
      );
    }
  }
  function Uf(e) {
    if (!e) return !1;
    var t = e._valueTracker;
    if (!t) return !0;
    var l = t.getValue(), a = "";
    return e && (a = Df(e) ? e.checked ? "true" : "false" : e.value), e = a, e !== l ? (t.setValue(e), !0) : !1;
  }
  var Rv = /[\n"\\]/g;
  function Wt(e) {
    return e.replace(
      Rv,
      function(t) {
        return "\\" + t.charCodeAt(0).toString(16) + " ";
      }
    );
  }
  function Vs(e, t, l, a, n, i, d, b) {
    e.name = "", d != null && typeof d != "function" && typeof d != "symbol" && typeof d != "boolean" ? e.type = d : e.removeAttribute("type"), t != null ? d === "number" ? (t === 0 && e.value === "" || e.value != t) && (e.value = "" + Gt(t)) : e.value !== "" + Gt(t) && (e.value = "" + Gt(t)) : d !== "submit" && d !== "reset" || e.removeAttribute("value"), t != null ? d === "number" && e.value == t ? $s(e, Gt(e.value)) : $s(e, Gt(t)) : l != null ? $s(e, Gt(l)) : a != null && e.removeAttribute("value"), n == null && i != null && (e.defaultChecked = !!i), n != null && (e.checked = n && typeof n != "function" && typeof n != "symbol"), b != null && typeof b != "function" && typeof b != "symbol" && typeof b != "boolean" ? e.name = "" + Gt(b) : e.removeAttribute("name");
  }
  function Hf(e, t, l, a, n, i, d, b) {
    if (i != null && typeof i != "function" && typeof i != "symbol" && typeof i != "boolean" && (e.type = i), t != null || l != null) {
      if (!(i !== "submit" && i !== "reset" || t != null)) {
        Xs(e);
        return;
      }
      l = l != null ? "" + Gt(l) : "", t = t != null ? "" + Gt(t) : l, b || t === e.value || (e.value = t), e.defaultValue = t;
    }
    a = a ?? n, a = typeof a != "function" && typeof a != "symbol" && !!a, e.checked = b ? e.checked : !!a, e.defaultChecked = !!a, d != null && typeof d != "function" && typeof d != "symbol" && typeof d != "boolean" && (e.name = d), Xs(e);
  }
  function $s(e, t) {
    e.defaultValue !== "" + t && (e.defaultValue = "" + t);
  }
  function fn(e, t, l, a) {
    if (e = e.options, t) {
      t = {};
      for (var n = 0; n < l.length; n++)
        t["$" + l[n]] = !0;
      for (l = 0; l < e.length; l++)
        n = t.hasOwnProperty("$" + e[l].value), e[l].selected !== n && (e[l].selected = n), n && a && (e[l].defaultSelected = !0);
    } else {
      for (l = "" + Gt(l), t = null, n = 0; n < e.length; n++) {
        if (e[n].value === l) {
          e[n].selected = !0, a && (e[n].defaultSelected = !0);
          return;
        }
        t !== null || e[n].disabled || (t = e[n]);
      }
      t !== null && (t.selected = !0);
    }
  }
  function Lf(e, t, l) {
    if (t != null && (t = "" + Gt(t), t !== e.value && (e.value = t), l == null)) {
      e.defaultValue !== t && (e.defaultValue = t);
      return;
    }
    e.defaultValue = l != null ? "" + Gt(l) : "";
  }
  function Bf(e, t, l, a) {
    if (t == null) {
      if (a != null) {
        if (l != null) throw Error(c(92));
        if (oe(a)) {
          if (1 < a.length) throw Error(c(93));
          a = a[0];
        }
        l = a;
      }
      l == null && (l = ""), t = l;
    }
    l = Gt(t), e.defaultValue = l, a = e.textContent, a === l && a !== "" && a !== null && (e.value = a), Xs(e);
  }
  function gn(e, t) {
    if (t) {
      var l = e.firstChild;
      if (l && l === e.lastChild && l.nodeType === 3) {
        l.nodeValue = t;
        return;
      }
    }
    e.textContent = t;
  }
  var Cv = new Set(
    "animationIterationCount aspectRatio borderImageOutset borderImageSlice borderImageWidth boxFlex boxFlexGroup boxOrdinalGroup columnCount columns flex flexGrow flexPositive flexShrink flexNegative flexOrder gridArea gridRow gridRowEnd gridRowSpan gridRowStart gridColumn gridColumnEnd gridColumnSpan gridColumnStart fontWeight lineClamp lineHeight opacity order orphans scale tabSize widows zIndex zoom fillOpacity floodOpacity stopOpacity strokeDasharray strokeDashoffset strokeMiterlimit strokeOpacity strokeWidth MozAnimationIterationCount MozBoxFlex MozBoxFlexGroup MozLineClamp msAnimationIterationCount msFlex msZoom msFlexGrow msFlexNegative msFlexOrder msFlexPositive msFlexShrink msGridColumn msGridColumnSpan msGridRow msGridRowSpan WebkitAnimationIterationCount WebkitBoxFlex WebKitBoxFlexGroup WebkitBoxOrdinalGroup WebkitColumnCount WebkitColumns WebkitFlex WebkitFlexGrow WebkitFlexPositive WebkitFlexShrink WebkitLineClamp".split(
      " "
    )
  );
  function kf(e, t, l) {
    var a = t.indexOf("--") === 0;
    l == null || typeof l == "boolean" || l === "" ? a ? e.setProperty(t, "") : t === "float" ? e.cssFloat = "" : e[t] = "" : a ? e.setProperty(t, l) : typeof l != "number" || l === 0 || Cv.has(t) ? t === "float" ? e.cssFloat = l : e[t] = ("" + l).trim() : e[t] = l + "px";
  }
  function qf(e, t, l) {
    if (t != null && typeof t != "object")
      throw Error(c(62));
    if (e = e.style, l != null) {
      for (var a in l)
        !l.hasOwnProperty(a) || t != null && t.hasOwnProperty(a) || (a.indexOf("--") === 0 ? e.setProperty(a, "") : a === "float" ? e.cssFloat = "" : e[a] = "", qe = !0);
      for (var n in t)
        a = t[n], t.hasOwnProperty(n) && l[n] !== a && (kf(e, n, a), qe = !0);
    } else
      for (var i in t)
        t.hasOwnProperty(i) && kf(e, i, t[i]);
  }
  function Qs(e) {
    if (e.indexOf("-") === -1) return !1;
    switch (e) {
      case "annotation-xml":
      case "color-profile":
      case "font-face":
      case "font-face-src":
      case "font-face-uri":
      case "font-face-format":
      case "font-face-name":
      case "missing-glyph":
        return !1;
      default:
        return !0;
    }
  }
  var jv = /* @__PURE__ */ new Map([
    ["acceptCharset", "accept-charset"],
    ["htmlFor", "for"],
    ["httpEquiv", "http-equiv"],
    ["crossOrigin", "crossorigin"],
    ["accentHeight", "accent-height"],
    ["alignmentBaseline", "alignment-baseline"],
    ["arabicForm", "arabic-form"],
    ["baselineShift", "baseline-shift"],
    ["capHeight", "cap-height"],
    ["clipPath", "clip-path"],
    ["clipRule", "clip-rule"],
    ["colorInterpolation", "color-interpolation"],
    ["colorInterpolationFilters", "color-interpolation-filters"],
    ["colorProfile", "color-profile"],
    ["colorRendering", "color-rendering"],
    ["dominantBaseline", "dominant-baseline"],
    ["enableBackground", "enable-background"],
    ["fillOpacity", "fill-opacity"],
    ["fillRule", "fill-rule"],
    ["floodColor", "flood-color"],
    ["floodOpacity", "flood-opacity"],
    ["fontFamily", "font-family"],
    ["fontSize", "font-size"],
    ["fontSizeAdjust", "font-size-adjust"],
    ["fontStretch", "font-stretch"],
    ["fontStyle", "font-style"],
    ["fontVariant", "font-variant"],
    ["fontWeight", "font-weight"],
    ["glyphName", "glyph-name"],
    ["glyphOrientationHorizontal", "glyph-orientation-horizontal"],
    ["glyphOrientationVertical", "glyph-orientation-vertical"],
    ["horizAdvX", "horiz-adv-x"],
    ["horizOriginX", "horiz-origin-x"],
    ["imageRendering", "image-rendering"],
    ["letterSpacing", "letter-spacing"],
    ["lightingColor", "lighting-color"],
    ["markerEnd", "marker-end"],
    ["markerMid", "marker-mid"],
    ["markerStart", "marker-start"],
    ["maskType", "mask-type"],
    ["overlinePosition", "overline-position"],
    ["overlineThickness", "overline-thickness"],
    ["paintOrder", "paint-order"],
    ["panose-1", "panose-1"],
    ["pointerEvents", "pointer-events"],
    ["renderingIntent", "rendering-intent"],
    ["shapeRendering", "shape-rendering"],
    ["stopColor", "stop-color"],
    ["stopOpacity", "stop-opacity"],
    ["strikethroughPosition", "strikethrough-position"],
    ["strikethroughThickness", "strikethrough-thickness"],
    ["strokeDasharray", "stroke-dasharray"],
    ["strokeDashoffset", "stroke-dashoffset"],
    ["strokeLinecap", "stroke-linecap"],
    ["strokeLinejoin", "stroke-linejoin"],
    ["strokeMiterlimit", "stroke-miterlimit"],
    ["strokeOpacity", "stroke-opacity"],
    ["strokeWidth", "stroke-width"],
    ["textAnchor", "text-anchor"],
    ["textDecoration", "text-decoration"],
    ["textRendering", "text-rendering"],
    ["transformOrigin", "transform-origin"],
    ["underlinePosition", "underline-position"],
    ["underlineThickness", "underline-thickness"],
    ["unicodeBidi", "unicode-bidi"],
    ["unicodeRange", "unicode-range"],
    ["unitsPerEm", "units-per-em"],
    ["vAlphabetic", "v-alphabetic"],
    ["vHanging", "v-hanging"],
    ["vIdeographic", "v-ideographic"],
    ["vMathematical", "v-mathematical"],
    ["vectorEffect", "vector-effect"],
    ["vertAdvY", "vert-adv-y"],
    ["vertOriginX", "vert-origin-x"],
    ["vertOriginY", "vert-origin-y"],
    ["wordSpacing", "word-spacing"],
    ["writingMode", "writing-mode"],
    ["xmlnsXlink", "xmlns:xlink"],
    ["xHeight", "x-height"]
  ]), Ov = /^[\u0000-\u001F ]*j[\r\n\t]*a[\r\n\t]*v[\r\n\t]*a[\r\n\t]*s[\r\n\t]*c[\r\n\t]*r[\r\n\t]*i[\r\n\t]*p[\r\n\t]*t[\r\n\t]*:/i;
  function Lr(e) {
    return Ov.test("" + e) ? "javascript:throw new Error('React has blocked a javascript: URL as a security precaution.')" : e;
  }
  function ml() {
  }
  var Zs = null;
  function Ks(e) {
    return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
  }
  var hn = null, pn = null;
  function Gf(e) {
    var t = cn(e);
    if (t && (e = t.stateNode)) {
      var l = e[Rt] || null;
      e: switch (e = t.stateNode, t.type) {
        case "input":
          if (Vs(
            e,
            l.value,
            l.defaultValue,
            l.defaultValue,
            l.checked,
            l.defaultChecked,
            l.type,
            l.name
          ), t = l.name, l.type === "radio" && t != null) {
            for (l = e; l.parentNode; ) l = l.parentNode;
            for (l = l.querySelectorAll(
              'input[name="' + Wt(
                "" + t
              ) + '"][type="radio"]'
            ), t = 0; t < l.length; t++) {
              var a = l[t];
              if (a !== e && a.form === e.form) {
                var n = a[Rt] || null;
                if (!n) throw Error(c(90));
                Vs(
                  a,
                  n.value,
                  n.defaultValue,
                  n.defaultValue,
                  n.checked,
                  n.defaultChecked,
                  n.type,
                  n.name
                );
              }
            }
            for (t = 0; t < l.length; t++)
              a = l[t], a.form === e.form && Uf(a);
          }
          break e;
        case "textarea":
          Lf(e, l.value, l.defaultValue);
          break e;
        case "select":
          t = l.value, t != null && fn(e, !!l.multiple, t, !1);
      }
    }
  }
  var Js = !1;
  function Yf(e, t, l) {
    if (Js) return e(t, l);
    Js = !0;
    try {
      var a = e(t);
      return a;
    } finally {
      if (Js = !1, (hn !== null || pn !== null) && (Bo(), hn && (t = hn, e = pn, pn = hn = null, Gf(t), e)))
        for (t = 0; t < e.length; t++) Gf(e[t]);
    }
  }
  function pi(e, t) {
    var l = e.stateNode;
    if (l === null) return null;
    var a = l[Rt] || null;
    if (a === null) return null;
    l = a[t];
    e: switch (t) {
      case "onClick":
      case "onClickCapture":
      case "onDoubleClick":
      case "onDoubleClickCapture":
      case "onMouseDown":
      case "onMouseDownCapture":
      case "onMouseMove":
      case "onMouseMoveCapture":
      case "onMouseUp":
      case "onMouseUpCapture":
      case "onMouseEnter":
        (a = !a.disabled) || (e = e.type, a = !(e === "button" || e === "input" || e === "select" || e === "textarea")), e = !a;
        break e;
      default:
        e = !1;
    }
    if (e) return null;
    if (l && typeof l != "function")
      throw Error(
        c(231, t, typeof l)
      );
    return l;
  }
  var Dl = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Fs = !1;
  if (Dl)
    try {
      var mi = {};
      Object.defineProperty(mi, "passive", {
        get: function() {
          Fs = !0;
        }
      }), window.addEventListener("test", mi, mi), window.removeEventListener("test", mi, mi);
    } catch {
      Fs = !1;
    }
  var Fl = null, Ws = null, Br = null;
  function Xf() {
    if (Br) return Br;
    var e, t = Ws, l = t.length, a, n = "value" in Fl ? Fl.value : Fl.textContent, i = n.length;
    for (e = 0; e < l && t[e] === n[e]; e++) ;
    var d = l - e;
    for (a = 1; a <= d && t[l - a] === n[i - a]; a++) ;
    return Br = n.slice(e, 1 < a ? 1 - a : void 0);
  }
  function kr(e) {
    var t = e.keyCode;
    return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
  }
  function qr() {
    return !0;
  }
  function Vf() {
    return !1;
  }
  function _t(e) {
    function t(l, a, n, i, d) {
      this._reactName = l, this._targetInst = n, this.type = a, this.nativeEvent = i, this.target = d, this.currentTarget = null;
      for (var b in e)
        e.hasOwnProperty(b) && (l = e[b], this[b] = l ? l(i) : i[b]);
      return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? qr : Vf, this.isPropagationStopped = Vf, this;
    }
    return _(t.prototype, {
      preventDefault: function() {
        this.defaultPrevented = !0;
        var l = this.nativeEvent;
        l && (l.preventDefault ? l.preventDefault() : typeof l.returnValue != "unknown" && (l.returnValue = !1), this.isDefaultPrevented = qr);
      },
      stopPropagation: function() {
        var l = this.nativeEvent;
        l && (l.stopPropagation ? l.stopPropagation() : typeof l.cancelBubble != "unknown" && (l.cancelBubble = !0), this.isPropagationStopped = qr);
      },
      persist: function() {
      },
      isPersistent: qr
    }), t;
  }
  var Wl = {
    eventPhase: 0,
    bubbles: 0,
    cancelable: 0,
    timeStamp: function(e) {
      return e.timeStamp || Date.now();
    },
    defaultPrevented: 0,
    isTrusted: 0
  }, Gr = _t(Wl), vi = _({}, Wl, { view: 0, detail: 0 }), Dv = _t(vi), Is, Ps, bi, Yr = _({}, vi, {
    screenX: 0,
    screenY: 0,
    clientX: 0,
    clientY: 0,
    pageX: 0,
    pageY: 0,
    ctrlKey: 0,
    shiftKey: 0,
    altKey: 0,
    metaKey: 0,
    getModifierState: tc,
    button: 0,
    buttons: 0,
    relatedTarget: function(e) {
      return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
    },
    movementX: function(e) {
      return "movementX" in e ? e.movementX : (e !== bi && (bi && e.type === "mousemove" ? (Is = e.screenX - bi.screenX, Ps = e.screenY - bi.screenY) : Ps = Is = 0, bi = e), Is);
    },
    movementY: function(e) {
      return "movementY" in e ? e.movementY : Ps;
    }
  }), $f = _t(Yr), Uv = _({}, Yr, { dataTransfer: 0 }), Hv = _t(Uv), Lv = _({}, vi, { relatedTarget: 0 }), ec = _t(Lv), Bv = _({}, Wl, {
    animationName: 0,
    elapsedTime: 0,
    pseudoElement: 0
  }), kv = _t(Bv), qv = _({}, Wl, {
    clipboardData: function(e) {
      return "clipboardData" in e ? e.clipboardData : window.clipboardData;
    }
  }), Gv = _t(qv), Yv = _({}, Wl, { data: 0 }), Qf = _t(Yv), Xv = {
    Esc: "Escape",
    Spacebar: " ",
    Left: "ArrowLeft",
    Up: "ArrowUp",
    Right: "ArrowRight",
    Down: "ArrowDown",
    Del: "Delete",
    Win: "OS",
    Menu: "ContextMenu",
    Apps: "ContextMenu",
    Scroll: "ScrollLock",
    MozPrintableKey: "Unidentified"
  }, Vv = {
    8: "Backspace",
    9: "Tab",
    12: "Clear",
    13: "Enter",
    16: "Shift",
    17: "Control",
    18: "Alt",
    19: "Pause",
    20: "CapsLock",
    27: "Escape",
    32: " ",
    33: "PageUp",
    34: "PageDown",
    35: "End",
    36: "Home",
    37: "ArrowLeft",
    38: "ArrowUp",
    39: "ArrowRight",
    40: "ArrowDown",
    45: "Insert",
    46: "Delete",
    112: "F1",
    113: "F2",
    114: "F3",
    115: "F4",
    116: "F5",
    117: "F6",
    118: "F7",
    119: "F8",
    120: "F9",
    121: "F10",
    122: "F11",
    123: "F12",
    144: "NumLock",
    145: "ScrollLock",
    224: "Meta"
  }, $v = {
    Alt: "altKey",
    Control: "ctrlKey",
    Meta: "metaKey",
    Shift: "shiftKey"
  };
  function Qv(e) {
    var t = this.nativeEvent;
    return t.getModifierState ? t.getModifierState(e) : (e = $v[e]) ? !!t[e] : !1;
  }
  function tc() {
    return Qv;
  }
  var Zv = _({}, vi, {
    key: function(e) {
      if (e.key) {
        var t = Xv[e.key] || e.key;
        if (t !== "Unidentified") return t;
      }
      return e.type === "keypress" ? (e = kr(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? Vv[e.keyCode] || "Unidentified" : "";
    },
    code: 0,
    location: 0,
    ctrlKey: 0,
    shiftKey: 0,
    altKey: 0,
    metaKey: 0,
    repeat: 0,
    locale: 0,
    getModifierState: tc,
    charCode: function(e) {
      return e.type === "keypress" ? kr(e) : 0;
    },
    keyCode: function(e) {
      return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
    },
    which: function(e) {
      return e.type === "keypress" ? kr(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
    }
  }), Kv = _t(Zv), Jv = _({}, Yr, {
    pointerId: 0,
    width: 0,
    height: 0,
    pressure: 0,
    tangentialPressure: 0,
    tiltX: 0,
    tiltY: 0,
    twist: 0,
    pointerType: 0,
    isPrimary: 0
  }), Zf = _t(Jv), Fv = _({}, Wl, { submitter: 0 }), Wv = _t(Fv), Iv = _({}, vi, {
    touches: 0,
    targetTouches: 0,
    changedTouches: 0,
    altKey: 0,
    metaKey: 0,
    ctrlKey: 0,
    shiftKey: 0,
    getModifierState: tc
  }), Pv = _t(Iv), eb = _({}, Wl, {
    propertyName: 0,
    elapsedTime: 0,
    pseudoElement: 0
  }), tb = _t(eb), lb = _({}, Yr, {
    deltaX: function(e) {
      return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
    },
    deltaY: function(e) {
      return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
    },
    deltaZ: 0,
    deltaMode: 0
  }), ab = _t(lb), nb = _({}, Wl, {
    newState: 0,
    oldState: 0,
    source: 0
  }), ib = _t(nb), rb = [9, 13, 27, 32], lc = Dl && "CompositionEvent" in window, yi = null;
  Dl && "documentMode" in document && (yi = document.documentMode);
  var ob = Dl && "TextEvent" in window && !yi, Kf = Dl && (!lc || yi && 8 < yi && 11 >= yi), Jf = " ", Ff = !1;
  function Wf(e, t) {
    switch (e) {
      case "keyup":
        return rb.indexOf(t.keyCode) !== -1;
      case "keydown":
        return t.keyCode !== 229;
      case "keypress":
      case "mousedown":
      case "focusout":
        return !0;
      default:
        return !1;
    }
  }
  function If(e) {
    return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
  }
  var mn = !1;
  function sb(e, t) {
    switch (e) {
      case "compositionend":
        return If(t);
      case "keypress":
        return t.which !== 32 ? null : (Ff = !0, Jf);
      case "textInput":
        return e = t.data, e === Jf && Ff ? null : e;
      default:
        return null;
    }
  }
  function cb(e, t) {
    if (mn)
      return e === "compositionend" || !lc && Wf(e, t) ? (e = Xf(), Br = Ws = Fl = null, mn = !1, e) : null;
    switch (e) {
      case "paste":
        return null;
      case "keypress":
        if (!(t.ctrlKey || t.altKey || t.metaKey) || t.ctrlKey && t.altKey) {
          if (t.char && 1 < t.char.length)
            return t.char;
          if (t.which) return String.fromCharCode(t.which);
        }
        return null;
      case "compositionend":
        return Kf && t.locale !== "ko" ? null : t.data;
      default:
        return null;
    }
  }
  var ub = {
    color: !0,
    date: !0,
    datetime: !0,
    "datetime-local": !0,
    email: !0,
    month: !0,
    number: !0,
    password: !0,
    range: !0,
    search: !0,
    tel: !0,
    text: !0,
    time: !0,
    url: !0,
    week: !0
  };
  function Pf(e) {
    var t = e && e.nodeName && e.nodeName.toLowerCase();
    return t === "input" ? !!ub[e.type] : t === "textarea";
  }
  function eg(e, t, l, a) {
    hn ? pn ? pn.push(a) : pn = [a] : hn = a, t = Vo(t, "onChange"), 0 < t.length && (l = new Gr(
      "onChange",
      "change",
      null,
      l,
      a
    ), e.push({ event: l, listeners: t }));
  }
  var xi = null, wi = null;
  function db(e) {
    G0(e, 0);
  }
  function Xr(e) {
    var t = hi(e);
    if (Uf(t)) return e;
  }
  function tg(e, t) {
    if (e === "change") return t;
  }
  var lg = !1;
  if (Dl) {
    var ac;
    if (Dl) {
      var nc = "oninput" in document;
      if (!nc) {
        var ag = document.createElement("div");
        ag.setAttribute("oninput", "return;"), nc = typeof ag.oninput == "function";
      }
      ac = nc;
    } else ac = !1;
    lg = ac && (!document.documentMode || 9 < document.documentMode);
  }
  function ng() {
    xi && (xi.detachEvent("onpropertychange", ig), wi = xi = null);
  }
  function ig(e) {
    if (e.propertyName === "value" && Xr(wi)) {
      var t = [];
      eg(
        t,
        wi,
        e,
        Ks(e)
      ), Yf(db, t);
    }
  }
  function fb(e, t, l) {
    e === "focusin" ? (ng(), xi = t, wi = l, xi.attachEvent("onpropertychange", ig)) : e === "focusout" && ng();
  }
  function gb(e) {
    if (e === "selectionchange" || e === "keyup" || e === "keydown")
      return Xr(wi);
  }
  function hb(e, t) {
    if (e === "click") return Xr(t);
  }
  function pb(e, t) {
    if (e === "input" || e === "change")
      return Xr(t);
  }
  function mb(e, t) {
    return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
  }
  var Yt = typeof Object.is == "function" ? Object.is : mb;
  function Si(e, t) {
    if (Yt(e, t)) return !0;
    if (typeof e != "object" || e === null || typeof t != "object" || t === null)
      return !1;
    var l = Object.keys(e), a = Object.keys(t);
    if (l.length !== a.length) return !1;
    for (a = 0; a < l.length; a++) {
      var n = l[a];
      if (!ci.call(t, n) || !Yt(e[n], t[n]))
        return !1;
    }
    return !0;
  }
  function ic(e) {
    if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
    try {
      return e.activeElement || e.body;
    } catch {
      return e.body;
    }
  }
  function rg(e) {
    for (; e && e.firstChild; ) e = e.firstChild;
    return e;
  }
  function og(e, t) {
    var l = rg(e);
    e = 0;
    for (var a; l; ) {
      if (l.nodeType === 3) {
        if (a = e + l.textContent.length, e <= t && a >= t)
          return { node: l, offset: t - e };
        e = a;
      }
      e: {
        for (; l; ) {
          if (l.nextSibling) {
            l = l.nextSibling;
            break e;
          }
          l = l.parentNode;
        }
        l = void 0;
      }
      l = rg(l);
    }
  }
  function sg(e, t) {
    return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? sg(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
  }
  function cg(e) {
    e = e != null && e.ownerDocument != null && e.ownerDocument.defaultView != null ? e.ownerDocument.defaultView : window;
    for (var t = ic(e.document); t instanceof e.HTMLIFrameElement; ) {
      try {
        var l = typeof t.contentWindow.location.href == "string";
      } catch {
        l = !1;
      }
      if (l) e = t.contentWindow;
      else break;
      t = ic(e.document);
    }
    return t;
  }
  function rc(e) {
    var t = e && e.nodeName && e.nodeName.toLowerCase();
    return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
  }
  var vb = Dl && "documentMode" in document && 11 >= document.documentMode, vn = null, oc = null, Ei = null, sc = !1;
  function ug(e, t, l) {
    var a = l.window === l ? l.document : l.nodeType === 9 ? l : l.ownerDocument;
    sc || vn == null || vn !== ic(a) || (a = vn, "selectionStart" in a && rc(a) ? a = { start: a.selectionStart, end: a.selectionEnd } : (a = (a.ownerDocument && a.ownerDocument.defaultView || window).getSelection(), a = {
      anchorNode: a.anchorNode,
      anchorOffset: a.anchorOffset,
      focusNode: a.focusNode,
      focusOffset: a.focusOffset
    }), Ei && Si(Ei, a) || (Ei = a, a = Vo(oc, "onSelect"), 0 < a.length && (t = new Gr(
      "onSelect",
      "select",
      null,
      t,
      l
    ), e.push({ event: t, listeners: a }), t.target = vn)));
  }
  function ja(e, t) {
    var l = {};
    return l[e.toLowerCase()] = t.toLowerCase(), l["Webkit" + e] = "webkit" + t, l["Moz" + e] = "moz" + t, l;
  }
  var bn = {
    animationend: ja("Animation", "AnimationEnd"),
    animationiteration: ja("Animation", "AnimationIteration"),
    animationstart: ja("Animation", "AnimationStart"),
    transitionrun: ja("Transition", "TransitionRun"),
    transitionstart: ja("Transition", "TransitionStart"),
    transitioncancel: ja("Transition", "TransitionCancel"),
    transitionend: ja("Transition", "TransitionEnd")
  }, cc = {}, dg = {};
  Dl && (dg = document.createElement("div").style, "AnimationEvent" in window || (delete bn.animationend.animation, delete bn.animationiteration.animation, delete bn.animationstart.animation), "TransitionEvent" in window || delete bn.transitionend.transition);
  function Oa(e) {
    if (cc[e]) return cc[e];
    if (!bn[e]) return e;
    var t = bn[e], l;
    for (l in t)
      if (t.hasOwnProperty(l) && l in dg)
        return cc[e] = t[l];
    return e;
  }
  var fg = Oa("animationend"), gg = Oa("animationiteration"), hg = Oa("animationstart"), bb = Oa("transitionrun"), yb = Oa("transitionstart"), xb = Oa("transitioncancel"), pg = Oa("transitionend"), mg = /* @__PURE__ */ new Map(), uc = "abort auxClick beforeToggle cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error fullscreenChange fullscreenError gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(
    " "
  );
  uc.push("scrollEnd");
  function ol(e, t) {
    mg.set(e, t), Ca(t, [e]);
  }
  var wb = 0;
  function Ul(e, t) {
    if (e.name != null && e.name !== "auto") return e.name;
    if (t.autoName !== null) return t.autoName;
    e = dl.identifierPrefix;
    var l = wb++;
    return e = "_" + e + "t_" + l.toString(32) + "_", t.autoName = e;
  }
  function vg(e) {
    if (e == null || typeof e == "string")
      return e;
    var t = null, l = Bn;
    if (l !== null)
      for (var a = 0; a < l.length; a++) {
        var n = e[l[a]];
        if (n != null) {
          if (n === "none") return "none";
          t = t == null ? n : t + (" " + n);
        }
      }
    return t ?? e.default;
  }
  function Hl(e, t) {
    return e = vg(e), t = vg(t), t == null ? e === "auto" ? null : e : t === "auto" ? null : t;
  }
  var Vr = typeof reportError == "function" ? reportError : function(e) {
    if (typeof window == "object" && typeof window.ErrorEvent == "function") {
      var t = new window.ErrorEvent("error", {
        bubbles: !0,
        cancelable: !0,
        message: typeof e == "object" && e !== null && typeof e.message == "string" ? String(e.message) : String(e),
        error: e
      });
      if (!window.dispatchEvent(t)) return;
    } else if (typeof process == "object" && typeof process.emit == "function") {
      process.emit("uncaughtException", e);
      return;
    }
    console.error(e);
  }, It = [], yn = 0, dc = 0;
  function $r() {
    for (var e = yn, t = dc = yn = 0; t < e; ) {
      var l = It[t];
      It[t++] = null;
      var a = It[t];
      It[t++] = null;
      var n = It[t];
      It[t++] = null;
      var i = It[t];
      if (It[t++] = null, a !== null && n !== null) {
        var d = a.pending;
        d === null ? n.next = n : (n.next = d.next, d.next = n), a.pending = n;
      }
      i !== 0 && bg(l, n, i);
    }
  }
  function Qr(e, t, l, a) {
    It[yn++] = e, It[yn++] = t, It[yn++] = l, It[yn++] = a, dc |= a, e.lanes |= a, e = e.alternate, e !== null && (e.lanes |= a);
  }
  function fc(e, t, l, a) {
    return Qr(e, t, l, a), Zr(e);
  }
  function Da(e, t) {
    return Qr(e, null, null, t), Zr(e);
  }
  function bg(e, t, l) {
    e.lanes |= l;
    var a = e.alternate;
    a !== null && (a.lanes |= l);
    for (var n = !1, i = e.return; i !== null; )
      i.childLanes |= l, a = i.alternate, a !== null && (a.childLanes |= l), i.tag === 22 && (e = i.stateNode, e === null || e._visibility & 1 || (n = !0)), e = i, i = i.return;
    return e.tag === 3 ? (i = e.stateNode, n && t !== null && (n = 31 - qt(l), e = i.hiddenUpdates, a = e[n], a === null ? e[n] = [t] : a.push(t), t.lane = l | 536870912), i) : null;
  }
  function Zr(e) {
    if (50 < $i)
      throw $i = 0, Lo = null, Error(c(185));
    for (var t = e.return; t !== null; )
      e = t, t = e.return;
    return e.tag === 3 ? e.stateNode : null;
  }
  var xn = {};
  function Sb(e, t, l, a) {
    this.tag = e, this.key = l, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.refCleanup = this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = a, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
  }
  function Ct(e, t, l, a) {
    return new Sb(e, t, l, a);
  }
  function gc(e) {
    return e = e.prototype, !(!e || !e.isReactComponent);
  }
  function Ll(e, t) {
    var l = e.alternate;
    return l === null ? (l = Ct(
      e.tag,
      t,
      e.key,
      e.mode
    ), l.elementType = e.elementType, l.type = e.type, l.stateNode = e.stateNode, l.alternate = e, e.alternate = l) : (l.pendingProps = t, l.type = e.type, l.flags = 0, l.subtreeFlags = 0, l.deletions = null), l.flags = e.flags & 1206910976, l.childLanes = e.childLanes, l.lanes = e.lanes, l.child = e.child, l.memoizedProps = e.memoizedProps, l.memoizedState = e.memoizedState, l.updateQueue = e.updateQueue, t = e.dependencies, l.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, l.sibling = e.sibling, l.index = e.index, l.ref = e.ref, l.refCleanup = e.refCleanup, l;
  }
  function yg(e, t) {
    e.flags &= 1206910978;
    var l = e.alternate;
    return l === null ? (e.childLanes = 0, e.lanes = t, e.child = null, e.subtreeFlags = 0, e.memoizedProps = null, e.memoizedState = null, e.updateQueue = null, e.dependencies = null, e.stateNode = null) : (e.childLanes = l.childLanes, e.lanes = l.lanes, e.child = l.child, e.subtreeFlags = 0, e.deletions = null, e.memoizedProps = l.memoizedProps, e.memoizedState = l.memoizedState, e.updateQueue = l.updateQueue, e.type = l.type, t = l.dependencies, e.dependencies = t === null ? null : {
      lanes: t.lanes,
      firstContext: t.firstContext
    }), e;
  }
  function Kr(e, t, l, a, n, i) {
    var d = 0;
    if (a = e, typeof a == "function") gc(a) && (d = 1);
    else if (typeof a == "string")
      d = Fy(
        e,
        l,
        lt.current
      ) ? 26 : e === "html" || e === "head" || e === "body" ? 27 : 5;
    else
      e: switch (a) {
        case Se:
          return e = Ct(31, l, t, n), e.elementType = Se, e.lanes = i, e;
        case le:
          return Ua(l.children, n, i, t);
        case P:
          d = 8, n |= 24;
          break;
        case de:
          return e = Ct(12, l, t, n | 2), e.elementType = de, e.lanes = i, e;
        case X:
          return e = Ct(13, l, t, n), e.elementType = X, e.lanes = i, e;
        case ie:
          return e = Ct(19, l, t, n), e.elementType = ie, e.lanes = i, e;
        case be:
        case T:
          return e = n | 32, e = Ct(30, l, t, e), e.elementType = T, e.lanes = i, e.stateNode = {
            autoName: null,
            paired: null,
            clones: null,
            ref: null
          }, e;
        default:
          if (typeof a == "object" && a !== null)
            switch (a.$$typeof) {
              case se:
                d = 10;
                break e;
              case me:
                d = 9;
                break e;
              case ne:
                d = 11;
                break e;
              case Z:
                d = 14;
                break e;
              case ge:
                d = 16, a = null;
                break e;
            }
          d = 29, l = Error(
            c(130, e === null ? "null" : typeof e, "")
          ), a = null;
      }
    return t = Ct(d, l, t, n), t.elementType = e, t.type = a, t.lanes = i, t;
  }
  function Ua(e, t, l, a) {
    return e = Ct(7, e, a, t), e.lanes = l, e;
  }
  function hc(e, t, l) {
    return e = Ct(6, e, null, t), e.lanes = l, e;
  }
  function xg(e) {
    var t = Ct(18, null, null, 0);
    return t.stateNode = e, t;
  }
  function pc(e, t, l) {
    return t = Ct(
      4,
      e.children !== null ? e.children : [],
      e.key,
      t
    ), t.lanes = l, t.stateNode = {
      containerInfo: e.containerInfo,
      pendingChildren: null,
      implementation: e.implementation
    }, t;
  }
  var wg = /* @__PURE__ */ new WeakMap();
  function Pt(e, t) {
    if (typeof e == "object" && e !== null) {
      var l = wg.get(e);
      return l !== void 0 ? l : (t = {
        value: e,
        source: t,
        stack: zr(t)
      }, wg.set(e, t), t);
    }
    return {
      value: e,
      source: t,
      stack: zr(t)
    };
  }
  var wn = [], Sn = 0, Jr = null, Ti = 0, el = [], tl = 0, Il = null, vl = 1, bl = "";
  function Bl(e, t) {
    wn[Sn++] = Ti, wn[Sn++] = Jr, Jr = e, Ti = t;
  }
  function Sg(e, t, l) {
    el[tl++] = vl, el[tl++] = bl, el[tl++] = Il, Il = e;
    var a = vl;
    e = bl;
    var n = 32 - qt(a) - 1;
    a &= ~(1 << n), l += 1;
    var i = 32 - qt(t) + n;
    if (30 < i) {
      var d = n - n % 5;
      i = (a & (1 << d) - 1).toString(32), a >>= d, n -= d, vl = 1 << 32 - qt(t) + n | l << n | a, bl = i + e;
    } else
      vl = 1 << i | l << n | a, bl = e;
  }
  function Fr(e) {
    e.return !== null && (Bl(e, 1), Sg(e, 1, 0));
  }
  function mc(e) {
    for (; e === Jr; )
      Jr = wn[--Sn], wn[Sn] = null, Ti = wn[--Sn], wn[Sn] = null;
    for (; e === Il; )
      Il = el[--tl], el[tl] = null, bl = el[--tl], el[tl] = null, vl = el[--tl], el[tl] = null;
  }
  function Eg(e, t) {
    el[tl++] = vl, el[tl++] = bl, el[tl++] = Il, vl = t.id, bl = t.overflow, Il = e;
  }
  var gt = null, Fe = null, Oe = !1, Pl = null, ll = !1, vc = Error(c(519));
  function ea(e) {
    var t = Error(
      c(
        418,
        1 < arguments.length && arguments[1] !== void 0 && arguments[1] ? "text" : "HTML",
        ""
      )
    );
    throw _i(Pt(t, e)), vc;
  }
  function Tg(e) {
    var t = e.stateNode, l = e.type, a = e.memoizedProps;
    switch (t[vt] = e, t[Rt] = a, l) {
      case "dialog":
        Ue("cancel", t), Ue("close", t);
        break;
      case "iframe":
      case "object":
      case "embed":
        Ue("load", t);
        break;
      case "video":
      case "audio":
        for (l = 0; l < Zi.length; l++)
          Ue(Zi[l], t);
        break;
      case "source":
        Ue("error", t);
        break;
      case "img":
      case "image":
      case "link":
        Ue("error", t), Ue("load", t);
        break;
      case "details":
        Ue("toggle", t);
        break;
      case "input":
        Ue("invalid", t), Hf(
          t,
          a.value,
          a.defaultValue,
          a.checked,
          a.defaultChecked,
          a.type,
          a.name,
          !0
        );
        break;
      case "select":
        Ue("invalid", t);
        break;
      case "textarea":
        Ue("invalid", t), Bf(t, a.value, a.defaultValue, a.children);
    }
    l = a.children, typeof l != "string" && typeof l != "number" && typeof l != "bigint" || t.textContent === "" + l || a.suppressHydrationWarning === !0 || $0(t.textContent, l) ? (a.popover != null && (Ue("beforetoggle", t), Ue("toggle", t)), a.onScroll != null && Ue("scroll", t), a.onScrollEnd != null && Ue("scrollend", t), a.onClick != null && (t.onclick = ml), t = !0) : t = !1, t || ea(e, !0);
  }
  function Wr(e) {
    for (gt = e.return; gt; )
      switch (gt.tag) {
        case 5:
        case 31:
        case 13:
          ll = !1;
          return;
        case 27:
        case 3:
          ll = !0;
          return;
        default:
          gt = gt.return;
      }
  }
  function En(e) {
    if (e !== gt) return !1;
    if (!Oe) return Wr(e), Oe = !0, !1;
    var t = e.tag, l;
    if ((l = t !== 3 && t !== 27) && ((l = t === 5) && (l = e.type, l = !(l !== "form" && l !== "button") || Zu(e.type, e.memoizedProps)), l = !l), l && Fe && ea(e), Wr(e), t === 13) {
      if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(317));
      Fe = up(e);
    } else if (t === 31) {
      if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(317));
      Fe = up(e);
    } else
      t === 27 ? (t = Fe, ma(e.type) ? (e = ld, ld = null, Fe = e) : Fe = t) : Fe = gt ? nl(e.stateNode.nextSibling) : null;
    return !0;
  }
  function Ha() {
    Fe = gt = null, Oe = !1;
  }
  function bc() {
    var e = Pl;
    return e !== null && (Dt === null ? Dt = e : Dt.push.apply(
      Dt,
      e
    ), Pl = null), e;
  }
  function _i(e) {
    Pl === null ? Pl = [e] : Pl.push(e);
  }
  var yc = ue(null), La = null, kl = null;
  function ta(e, t, l) {
    Te(yc, t._currentValue), t._currentValue = l;
  }
  function ql(e) {
    e._currentValue = yc.current, ze(yc);
  }
  function Ir(e, t, l) {
    for (; e !== null; ) {
      var a = e.alternate;
      if ((e.childLanes & t) !== t ? (e.childLanes |= t, a !== null && (a.childLanes |= t)) : a !== null && (a.childLanes & t) !== t && (a.childLanes |= t), e === l) break;
      e = e.return;
    }
  }
  function xc(e, t, l, a) {
    var n = e.child;
    for (n !== null && (n.return = e); n !== null; ) {
      var i = n.dependencies;
      if (i !== null) {
        var d = n.child;
        i = i.firstContext;
        e: for (; i !== null; ) {
          var b = i;
          i = n;
          for (var M = 0; M < t.length; M++)
            if (b.context === t[M]) {
              i.lanes |= l, b = i.alternate, b !== null && (b.lanes |= l), Ir(
                i.return,
                l,
                e
              ), a || (d = null);
              break e;
            }
          i = b.next;
        }
      } else if (n.tag === 18) {
        if (d = n.return, d === null) throw Error(c(341));
        d.lanes |= l, i = d.alternate, i !== null && (i.lanes |= l), Ir(d, l, e), d = null;
      } else
        n.tag === 13 && n.memoizedState !== null && n.memoizedState.dehydrated === null ? (n.lanes |= l, d = n.alternate, d !== null && (d.lanes |= l), Ir(
          n.return,
          l,
          e
        ), d = n.child, d = d !== null ? d.sibling : null) : d = n.child;
      if (d !== null) d.return = n;
      else
        for (d = n; d !== null; ) {
          if (d === e) {
            d = null;
            break;
          }
          if (n = d.sibling, n !== null) {
            n.return = d.return, d = n;
            break;
          }
          d = d.return;
        }
      n = d;
    }
  }
  function Ba(e, t, l, a) {
    e = null;
    for (var n = t, i = !1; n !== null; ) {
      if (!i) {
        if ((n.flags & 524288) !== 0) i = !0;
        else if ((n.flags & 262144) !== 0) break;
      }
      if (n.tag === 10) {
        var d = n.alternate;
        if (d === null) throw Error(c(387));
        if (d = d.memoizedProps, d !== null) {
          var b = n.type;
          Yt(n.pendingProps.value, d.value) || (e !== null ? e.push(b) : e = [b]);
        }
      } else if (n === Ce.current) {
        if (d = n.alternate, d === null) throw Error(c(387));
        d.memoizedState.memoizedState !== n.memoizedState.memoizedState && (e !== null ? e.push(Kn) : e = [Kn]);
      }
      n = n.return;
    }
    return e !== null && xc(
      t,
      e,
      l,
      a
    ), t.flags |= 262144, e !== null;
  }
  function Pr(e) {
    for (e = e.firstContext; e !== null; ) {
      if (!Yt(
        e.context._currentValue,
        e.memoizedValue
      ))
        return !0;
      e = e.next;
    }
    return !1;
  }
  function ka(e) {
    La = e, kl = null, e = e.dependencies, e !== null && (e.firstContext = null);
  }
  function bt(e) {
    return _g(La, e);
  }
  function eo(e, t) {
    return La === null && ka(e), _g(e, t);
  }
  function _g(e, t) {
    var l = t._currentValue;
    if (t = { context: t, memoizedValue: l, next: null }, kl === null) {
      if (e === null) throw Error(c(308));
      kl = t, e.dependencies = { lanes: 0, firstContext: t }, e.flags |= 524288;
    } else kl = kl.next = t;
    return l;
  }
  var Eb = typeof AbortController < "u" ? AbortController : function() {
    var e = [], t = this.signal = {
      aborted: !1,
      addEventListener: function(l, a) {
        e.push(a);
      }
    };
    this.abort = function() {
      t.aborted = !0, e.forEach(function(l) {
        return l();
      });
    };
  }, Tb = r.unstable_scheduleCallback, _b = r.unstable_NormalPriority, ot = {
    $$typeof: se,
    Consumer: null,
    Provider: null,
    _currentValue: null,
    _currentValue2: null,
    _threadCount: 0
  };
  function wc() {
    return {
      controller: new Eb(),
      data: /* @__PURE__ */ new Map(),
      refCount: 0
    };
  }
  function Mi(e) {
    e.refCount--, e.refCount === 0 && Tb(_b, function() {
      e.controller.abort();
    });
  }
  function Mg(e, t) {
    if ((e.pendingLanes & 4194048) !== 0) {
      var l = e.transitionTypes;
      for (l === null && (l = e.transitionTypes = []), e = 0; e < t.length; e++) {
        var a = t[e];
        l.indexOf(a) === -1 && l.push(a);
      }
    }
  }
  var zi = null;
  function Mb(e) {
    var t = e.transitionTypes;
    return e.transitionTypes = null, t;
  }
  var Ni = null, Sc = 0, qa = 0, Tn = null;
  function zb(e, t) {
    if (Ni === null) {
      var l = Ni = [];
      Sc = 0, qa = Bu(), Tn = {
        status: "pending",
        value: void 0,
        then: function(a) {
          l.push(a);
        }
      };
    }
    return Sc++, t.then(zg, zg), t;
  }
  function zg() {
    if (--Sc === 0 && (zi = null, Ni !== null)) {
      Tn !== null && (Tn.status = "fulfilled");
      var e = Ni;
      Ni = null, qa = 0, Tn = null;
      for (var t = 0; t < e.length; t++) (0, e[t])();
    }
  }
  function Nb(e, t) {
    var l = [], a = {
      status: "pending",
      value: null,
      reason: null,
      then: function(n) {
        l.push(n);
      }
    };
    return e.then(
      function() {
        a.status = "fulfilled", a.value = t;
        for (var n = 0; n < l.length; n++) (0, l[n])(t);
      },
      function(n) {
        for (a.status = "rejected", a.reason = n, n = 0; n < l.length; n++)
          (0, l[n])(void 0);
      }
    ), a;
  }
  var Ng = W.S;
  W.S = function(e, t) {
    if (x0 = Bt(), typeof t == "object" && t !== null && typeof t.then == "function" && zb(e, t), zi !== null)
      for (var l = Yn; l !== null; )
        Mg(l, zi), l = l.next;
    if (l = e.types, l !== null) {
      for (var a = Yn; a !== null; )
        Mg(a, l), a = a.next;
      if (qa !== 0) {
        a = zi, a === null && (a = zi = []);
        for (var n = 0; n < l.length; n++) {
          var i = l[n];
          a.indexOf(i) === -1 && a.push(i);
        }
      }
    }
    Ng !== null && Ng(e, t);
  };
  var Ga = ue(null);
  function Ec() {
    var e = Ga.current;
    return e !== null ? e : Je.pooledCache;
  }
  function to(e, t) {
    t === null ? Te(Ga, Ga.current) : Te(Ga, t.pool);
  }
  function Ag() {
    var e = Ec();
    return e === null ? null : { parent: ot._currentValue, pool: e };
  }
  var _n = Error(c(460)), Tc = Error(c(474)), lo = Error(c(542)), ao = { then: function() {
  } };
  function Rg(e) {
    return e = e.status, e === "fulfilled" || e === "rejected";
  }
  function Cg(e, t, l) {
    switch (l = e[l], l === void 0 ? e.push(t) : l !== t && (t.then(ml, ml), t = l), t.status) {
      case "fulfilled":
        return t.value;
      case "rejected":
        throw e = t.reason, Og(e), e === void 0 && !("reason" in t) ? Error(c(600)) : e;
      default:
        if (typeof t.status == "string") t.then(ml, ml);
        else {
          if (e = Je, e !== null && 100 < e.shellSuspendCounter)
            throw Error(c(482));
          e = t, e.status = "pending", e.then(
            function(a) {
              if (t.status === "pending") {
                var n = t;
                n.status = "fulfilled", n.value = a;
              }
            },
            function(a) {
              if (t.status === "pending") {
                var n = t;
                n.status = "rejected", n.reason = a;
              }
            }
          );
        }
        switch (t.status) {
          case "fulfilled":
            return t.value;
          case "rejected":
            throw e = t.reason, Og(e), e;
        }
        throw Xa = t, _n;
    }
  }
  function Ya(e) {
    try {
      var t = e._init;
      return t(e._payload);
    } catch (l) {
      throw l !== null && typeof l == "object" && typeof l.then == "function" ? (Xa = l, _n) : l;
    }
  }
  var Xa = null;
  function jg() {
    if (Xa === null) throw Error(c(459));
    var e = Xa;
    return Xa = null, e;
  }
  function Og(e) {
    if (e === _n || e === lo)
      throw Error(c(483));
  }
  var Mn = null, Ai = 0;
  function no(e) {
    var t = Ai;
    return Ai += 1, Mn === null && (Mn = []), Cg(Mn, e, t);
  }
  function la(e, t) {
    t = t.props.ref, e.ref = t !== void 0 ? t : null;
  }
  function io(e, t) {
    throw t.$$typeof === j ? Error(c(525)) : (e = Object.prototype.toString.call(t), Error(
      c(
        31,
        e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e
      )
    ));
  }
  function Dg(e) {
    function t(B, D) {
      if (e) {
        var q = B.deletions;
        q === null ? (B.deletions = [D], B.flags |= 16) : q.push(D);
      }
    }
    function l(B, D) {
      if (!e) return null;
      for (; D !== null; )
        t(B, D), D = D.sibling;
      return null;
    }
    function a(B) {
      for (var D = /* @__PURE__ */ new Map(); B !== null; )
        B.key === null ? D.set(B.index, B) : D.set(B.key, B), B = B.sibling;
      return D;
    }
    function n(B, D) {
      return B = Ll(B, D), B.index = 0, B.sibling = null, B;
    }
    function i(B, D, q) {
      return B.index = q, e ? (q = B.alternate, q !== null ? (q = q.index, q < D ? (B.flags |= 2, D) : q) : (B.flags |= 134217730, D)) : (B.flags |= 1048576, D);
    }
    function d(B) {
      return e && B.alternate === null && (B.flags |= 134217730), B;
    }
    function b(B, D, q, ee) {
      return D === null || D.tag !== 6 ? (D = hc(q, B.mode, ee), D.return = B, D) : (D = n(D, q), D.return = B, D);
    }
    function M(B, D, q, ee) {
      var pe = q.type;
      return pe === le ? (B = Q(
        B,
        D,
        q.props.children,
        ee,
        q.key
      ), la(B, q), B) : D !== null && (D.elementType === pe || typeof pe == "object" && pe !== null && pe.$$typeof === ge && Ya(pe) === D.type) ? (D = n(D, q.props), la(D, q), D.return = B, D) : (D = Kr(
        q.type,
        q.key,
        q.props,
        null,
        B.mode,
        ee
      ), la(D, q), D.return = B, D);
    }
    function k(B, D, q, ee) {
      return D === null || D.tag !== 4 || D.stateNode.containerInfo !== q.containerInfo || D.stateNode.implementation !== q.implementation ? (D = pc(q, B.mode, ee), D.return = B, D) : (D = n(D, q.children || []), D.return = B, D);
    }
    function Q(B, D, q, ee, pe) {
      return D === null || D.tag !== 7 ? (D = Ua(
        q,
        B.mode,
        ee,
        pe
      ), D.return = B, D) : (D = n(D, q), D.return = B, D);
    }
    function te(B, D, q) {
      if (typeof D == "string" && D !== "" || typeof D == "number" || typeof D == "bigint")
        return D = hc(
          "" + D,
          B.mode,
          q
        ), D.return = B, D;
      if (typeof D == "object" && D !== null) {
        switch (D.$$typeof) {
          case J:
            return q = Kr(
              D.type,
              D.key,
              D.props,
              null,
              B.mode,
              q
            ), la(q, D), q.return = B, q;
          case Y:
            return D = pc(
              D,
              B.mode,
              q
            ), D.return = B, D;
          case ge:
            return D = Ya(D), te(B, D, q);
        }
        if (oe(D) || re(D))
          return D = Ua(
            D,
            B.mode,
            q,
            null
          ), D.return = B, D;
        if (typeof D.then == "function")
          return te(B, no(D), q);
        if (D.$$typeof === se)
          return te(
            B,
            eo(B, D),
            q
          );
        io(B, D);
      }
      return null;
    }
    function H(B, D, q, ee) {
      var pe = D !== null ? D.key : null;
      if (typeof q == "string" && q !== "" || typeof q == "number" || typeof q == "bigint")
        return pe !== null ? null : b(B, D, "" + q, ee);
      if (typeof q == "object" && q !== null) {
        switch (q.$$typeof) {
          case J:
            return q.key === pe ? M(B, D, q, ee) : null;
          case Y:
            return q.key === pe ? k(B, D, q, ee) : null;
          case ge:
            return q = Ya(q), H(B, D, q, ee);
        }
        if (oe(q) || re(q))
          return pe !== null ? null : Q(B, D, q, ee, null);
        if (typeof q.then == "function")
          return H(
            B,
            D,
            no(q),
            ee
          );
        if (q.$$typeof === se)
          return H(
            B,
            D,
            eo(B, q),
            ee
          );
        io(B, q);
      }
      return null;
    }
    function G(B, D, q, ee, pe) {
      if (typeof ee == "string" && ee !== "" || typeof ee == "number" || typeof ee == "bigint")
        return B = B.get(q) || null, b(D, B, "" + ee, pe);
      if (typeof ee == "object" && ee !== null) {
        switch (ee.$$typeof) {
          case J:
            return B = B.get(
              ee.key === null ? q : ee.key
            ) || null, M(D, B, ee, pe);
          case Y:
            return B = B.get(
              ee.key === null ? q : ee.key
            ) || null, k(D, B, ee, pe);
          case ge:
            return ee = Ya(ee), G(
              B,
              D,
              q,
              ee,
              pe
            );
        }
        if (oe(ee) || re(ee))
          return B = B.get(q) || null, Q(D, B, ee, pe, null);
        if (typeof ee.then == "function")
          return G(
            B,
            D,
            q,
            no(ee),
            pe
          );
        if (ee.$$typeof === se)
          return G(
            B,
            D,
            q,
            eo(D, ee),
            pe
          );
        io(D, ee);
      }
      return null;
    }
    function fe(B, D, q, ee) {
      for (var pe = null, Be = null, ye = D, we = D = 0, ut = null; ye !== null && we < q.length; we++) {
        ye.index > we ? (ut = ye, ye = null) : ut = ye.sibling;
        var ke = H(
          B,
          ye,
          q[we],
          ee
        );
        if (ke === null) {
          ye === null && (ye = ut);
          break;
        }
        e && ye && ke.alternate === null && t(B, ye), D = i(ke, D, we), Be === null ? pe = ke : Be.sibling = ke, Be = ke, ye = ut;
      }
      if (we === q.length)
        return l(B, ye), Oe && Bl(B, we), pe;
      if (ye === null) {
        for (; we < q.length; we++)
          ye = te(B, q[we], ee), ye !== null && (D = i(
            ye,
            D,
            we
          ), Be === null ? pe = ye : Be.sibling = ye, Be = ye);
        return Oe && Bl(B, we), pe;
      }
      for (ye = a(ye); we < q.length; we++)
        ut = G(
          ye,
          B,
          we,
          q[we],
          ee
        ), ut !== null && (e && (ke = ut.alternate, ke !== null && ye.delete(ke.key === null ? we : ke.key)), D = i(
          ut,
          D,
          we
        ), Be === null ? pe = ut : Be.sibling = ut, Be = ut);
      return e && ye.forEach(function(wa) {
        return t(B, wa);
      }), Oe && Bl(B, we), pe;
    }
    function ve(B, D, q, ee) {
      if (q == null) throw Error(c(151));
      for (var pe = null, Be = null, ye = D, we = D = 0, ut = null, ke = q.next(); ye !== null && !ke.done; we++, ke = q.next()) {
        ye.index > we ? (ut = ye, ye = null) : ut = ye.sibling;
        var wa = H(B, ye, ke.value, ee);
        if (wa === null) {
          ye === null && (ye = ut);
          break;
        }
        e && ye && wa.alternate === null && t(B, ye), D = i(wa, D, we), Be === null ? pe = wa : Be.sibling = wa, Be = wa, ye = ut;
      }
      if (ke.done)
        return l(B, ye), Oe && Bl(B, we), pe;
      if (ye === null) {
        for (; !ke.done; we++, ke = q.next())
          ke = te(B, ke.value, ee), ke !== null && (D = i(ke, D, we), Be === null ? pe = ke : Be.sibling = ke, Be = ke);
        return Oe && Bl(B, we), pe;
      }
      for (ye = a(ye); !ke.done; we++, ke = q.next())
        ke = G(ye, B, we, ke.value, ee), ke !== null && (e && (ut = ke.alternate, ut !== null && ye.delete(
          ut.key === null ? we : ut.key
        )), D = i(ke, D, we), Be === null ? pe = ke : Be.sibling = ke, Be = ke);
      return e && ye.forEach(function(sx) {
        return t(B, sx);
      }), Oe && Bl(B, we), pe;
    }
    function Ae(B, D, q, ee) {
      if (typeof q == "object" && q !== null && q.type === le && q.key === null && q.props.ref === void 0 && (q = q.props.children), typeof q == "object" && q !== null) {
        switch (q.$$typeof) {
          case J:
            e: {
              for (var pe = q.key; D !== null; ) {
                if (D.key === pe) {
                  if (pe = q.type, pe === le) {
                    if (D.tag === 7) {
                      l(
                        B,
                        D.sibling
                      ), ee = n(
                        D,
                        q.props.children
                      ), la(ee, q), ee.return = B, B = ee;
                      break e;
                    }
                  } else if (D.elementType === pe || typeof pe == "object" && pe !== null && pe.$$typeof === ge && Ya(pe) === D.type) {
                    l(
                      B,
                      D.sibling
                    ), ee = n(D, q.props), la(ee, q), ee.return = B, B = ee;
                    break e;
                  }
                  l(B, D);
                  break;
                } else t(B, D);
                D = D.sibling;
              }
              q.type === le ? (ee = Ua(
                q.props.children,
                B.mode,
                ee,
                q.key
              ), la(ee, q), ee.return = B, B = ee) : (ee = Kr(
                q.type,
                q.key,
                q.props,
                null,
                B.mode,
                ee
              ), la(ee, q), ee.return = B, B = ee);
            }
            return d(B);
          case Y:
            e: {
              for (pe = q.key; D !== null; ) {
                if (D.key === pe)
                  if (D.tag === 4 && D.stateNode.containerInfo === q.containerInfo && D.stateNode.implementation === q.implementation) {
                    l(
                      B,
                      D.sibling
                    ), ee = n(D, q.children || []), ee.return = B, B = ee;
                    break e;
                  } else {
                    l(B, D);
                    break;
                  }
                else t(B, D);
                D = D.sibling;
              }
              ee = pc(q, B.mode, ee), ee.return = B, B = ee;
            }
            return d(B);
          case ge:
            return q = Ya(q), Ae(
              B,
              D,
              q,
              ee
            );
        }
        if (oe(q))
          return fe(
            B,
            D,
            q,
            ee
          );
        if (re(q)) {
          if (pe = re(q), typeof pe != "function") throw Error(c(150));
          return q = pe.call(q), ve(
            B,
            D,
            q,
            ee
          );
        }
        if (typeof q.then == "function")
          return Ae(
            B,
            D,
            no(q),
            ee
          );
        if (q.$$typeof === se)
          return Ae(
            B,
            D,
            eo(B, q),
            ee
          );
        io(B, q);
      }
      return typeof q == "string" && q !== "" || typeof q == "number" || typeof q == "bigint" ? (q = "" + q, D !== null && D.tag === 6 ? (l(B, D.sibling), ee = n(D, q), ee.return = B, B = ee) : (l(B, D), ee = hc(q, B.mode, ee), ee.return = B, B = ee), d(B)) : l(B, D);
    }
    return function(B, D, q, ee) {
      try {
        Ai = 0;
        var pe = Ae(
          B,
          D,
          q,
          ee
        );
        return Mn = null, pe;
      } catch (ye) {
        if (ye === _n || ye === lo) throw ye;
        var Be = Ct(29, ye, null, B.mode);
        return Be.lanes = ee, Be.return = B, Be;
      }
    };
  }
  var Va = Dg(!0), Ug = Dg(!1), aa = !1;
  function _c(e) {
    e.updateQueue = {
      baseState: e.memoizedState,
      firstBaseUpdate: null,
      lastBaseUpdate: null,
      shared: { pending: null, lanes: 0, hiddenCallbacks: null },
      callbacks: null
    };
  }
  function Mc(e, t) {
    e = e.updateQueue, t.updateQueue === e && (t.updateQueue = {
      baseState: e.baseState,
      firstBaseUpdate: e.firstBaseUpdate,
      lastBaseUpdate: e.lastBaseUpdate,
      shared: e.shared,
      callbacks: null
    });
  }
  function na(e) {
    return { lane: e, tag: 0, payload: null, callback: null, next: null };
  }
  function ia(e, t, l) {
    var a = e.updateQueue;
    if (a === null) return null;
    if (a = a.shared, (Ge & 2) !== 0) {
      var n = a.pending;
      return n === null ? t.next = t : (t.next = n.next, n.next = t), a.pending = t, t = Zr(e), bg(e, null, l), t;
    }
    return Qr(e, a, t, l), Zr(e);
  }
  function Ri(e, t, l) {
    if (t = t.updateQueue, t !== null && (t = t.shared, (l & 4194048) !== 0)) {
      var a = t.lanes;
      a &= e.pendingLanes, l |= a, t.lanes = l, Sf(e, l);
    }
  }
  function zc(e, t) {
    var l = e.updateQueue, a = e.alternate;
    if (a !== null && (a = a.updateQueue, l === a)) {
      var n = null, i = null;
      if (l = l.firstBaseUpdate, l !== null) {
        do {
          var d = {
            lane: l.lane,
            tag: l.tag,
            payload: l.payload,
            callback: null,
            next: null
          };
          i === null ? n = i = d : i = i.next = d, l = l.next;
        } while (l !== null);
        i === null ? n = i = t : i = i.next = t;
      } else n = i = t;
      l = {
        baseState: a.baseState,
        firstBaseUpdate: n,
        lastBaseUpdate: i,
        shared: a.shared,
        callbacks: a.callbacks
      }, e.updateQueue = l;
      return;
    }
    e = l.lastBaseUpdate, e === null ? l.firstBaseUpdate = t : e.next = t, l.lastBaseUpdate = t;
  }
  var Nc = !1;
  function Ci() {
    if (Nc) {
      var e = Tn;
      if (e !== null) throw e;
    }
  }
  function ji(e, t, l, a) {
    Nc = !1;
    var n = e.updateQueue;
    aa = !1;
    var i = n.firstBaseUpdate, d = n.lastBaseUpdate, b = n.shared.pending;
    if (b !== null) {
      n.shared.pending = null;
      var M = b, k = M.next;
      M.next = null, d === null ? i = k : d.next = k, d = M;
      var Q = e.alternate;
      Q !== null && (Q = Q.updateQueue, b = Q.lastBaseUpdate, b !== d && (b === null ? Q.firstBaseUpdate = k : b.next = k, Q.lastBaseUpdate = M));
    }
    if (i !== null) {
      var te = n.baseState;
      d = 0, Q = k = M = null, b = i;
      do {
        var H = b.lane & -536870913, G = H !== b.lane;
        if (G ? (Le & H) === H : (a & H) === H) {
          H !== 0 && H === qa && (Nc = !0), Q !== null && (Q = Q.next = {
            lane: 0,
            tag: b.tag,
            payload: b.payload,
            callback: null,
            next: null
          });
          e: {
            var fe = e, ve = b;
            H = t;
            var Ae = l;
            switch (ve.tag) {
              case 1:
                if (fe = ve.payload, typeof fe == "function") {
                  te = fe.call(Ae, te, H);
                  break e;
                }
                te = fe;
                break e;
              case 3:
                fe.flags = fe.flags & -65537 | 128;
              case 0:
                if (fe = ve.payload, H = typeof fe == "function" ? fe.call(Ae, te, H) : fe, H == null) break e;
                te = _({}, te, H);
                break e;
              case 2:
                aa = !0;
            }
          }
          H = b.callback, H !== null && (e.flags |= 64, G && (e.flags |= 8192), G = n.callbacks, G === null ? n.callbacks = [H] : G.push(H));
        } else
          G = {
            lane: H,
            tag: b.tag,
            payload: b.payload,
            callback: b.callback,
            next: null
          }, Q === null ? (k = Q = G, M = te) : Q = Q.next = G, d |= H;
        if (b = b.next, b === null) {
          if (b = n.shared.pending, b === null)
            break;
          G = b, b = G.next, G.next = null, n.lastBaseUpdate = G, n.shared.pending = null;
        }
      } while (!0);
      Q === null && (M = te), n.baseState = M, n.firstBaseUpdate = k, n.lastBaseUpdate = Q, i === null && (n.shared.lanes = 0), fa |= d, e.lanes = d, e.memoizedState = te;
    }
  }
  function Hg(e, t) {
    if (typeof e != "function")
      throw Error(c(191, e));
    e.call(t);
  }
  function Lg(e, t) {
    var l = e.callbacks;
    if (l !== null)
      for (e.callbacks = null, e = 0; e < l.length; e++)
        Hg(l[e], t);
  }
  var ra = ue(null), ro = ue(0);
  function Bg(e, t) {
    e = $l, Te(ro, e), Te(ra, t), $l = e | t.baseLanes;
  }
  function Ac() {
    Te(ro, $l), Te(ra, ra.current);
  }
  function Rc() {
    $l = ro.current, ze(ra), ze(ro);
  }
  var yt = ue(null), Tt = null;
  function oa(e) {
    var t = e.alternate;
    Te(xt, xt.current & 1), Te(yt, e), Tt === null && (t === null || ra.current !== null || t.memoizedState !== null) && (Tt = e);
  }
  function Cc(e) {
    Te(xt, xt.current), Te(yt, e), Tt === null && (Tt = e);
  }
  function kg(e) {
    e.tag === 22 ? (Te(xt, xt.current), Te(yt, e), Tt === null && (Tt = e)) : sa();
  }
  function sa() {
    Te(xt, xt.current), Te(yt, yt.current);
  }
  function Xt(e) {
    ze(yt), Tt === e && (Tt = null), ze(xt);
  }
  var xt = ue(0);
  function Oi(e, t) {
    Te(yt, yt.current), Te(xt, t);
  }
  function jc(e) {
    ze(xt), ze(yt), Tt === e && (Tt = null);
  }
  function oo(e) {
    for (var t = e; t !== null; ) {
      if (t.tag === 13) {
        var l = t.memoizedState;
        if (l !== null && (l = l.dehydrated, l === null || ed(l) || td(l)))
          return t;
      } else if (t.tag === 19 && t.memoizedProps.revealOrder !== "independent") {
        if ((t.flags & 128) !== 0) return t;
      } else if (t.child !== null) {
        t.child.return = t, t = t.child;
        continue;
      }
      if (t === e) break;
      for (; t.sibling === null; ) {
        if (t.return === null || t.return === e) return null;
        t = t.return;
      }
      t.sibling.return = t.return, t = t.sibling;
    }
    return null;
  }
  var Gl = 0, Ne = null, Ze = null, st = null, so = !1, zn = !1, $a = !1, co = 0, Di = 0, Nn = null, Ab = 0;
  function et() {
    throw Error(c(321));
  }
  function Oc(e, t) {
    if (t === null) return !1;
    for (var l = 0; l < t.length && l < e.length; l++)
      if (!Yt(e[l], t[l])) return !1;
    return !0;
  }
  function Dc(e, t, l, a, n, i) {
    return Gl = i, Ne = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, W.H = e === null || e.memoizedState === null ? Sh : Eh, $a = !1, i = l(a, n), $a = !1, zn && (i = Gg(
      t,
      l,
      a,
      n
    )), qg(e), i;
  }
  function qg(e) {
    W.H = vo;
    var t = Ze !== null && Ze.next !== null;
    if (Gl = 0, st = Ze = Ne = null, so = !1, Di = 0, Nn = null, t) throw Error(c(300));
    e === null || ct || (e = e.dependencies, e !== null && Pr(e) && (ct = !0));
  }
  function Gg(e, t, l, a) {
    Ne = e;
    var n = 0;
    do {
      if (zn && (Nn = null), Di = 0, zn = !1, 25 <= n) throw Error(c(301));
      if (n += 1, st = Ze = null, e.updateQueue != null) {
        var i = e.updateQueue;
        i.lastEffect = null, i.events = null, i.stores = null, i.memoCache != null && (i.memoCache.index = 0);
      }
      W.H = Lb, i = t(l, a);
    } while (zn);
    return i;
  }
  function Rb() {
    var e = W.H, t = e.useState()[0];
    return t = typeof t.then == "function" ? Ui(t) : t, e = e.useState()[0], (Ze !== null ? Ze.memoizedState : null) !== e && (Ne.flags |= 1024), t;
  }
  function Uc() {
    var e = co !== 0;
    return co = 0, e;
  }
  function Hc(e, t, l) {
    t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l;
  }
  function Lc(e) {
    if (so) {
      for (e = e.memoizedState; e !== null; ) {
        var t = e.queue;
        t !== null && (t.pending = null), e = e.next;
      }
      so = !1;
    }
    Gl = 0, st = Ze = Ne = null, zn = !1, Di = co = 0, Nn = null;
  }
  function Mt() {
    var e = {
      memoizedState: null,
      baseState: null,
      baseQueue: null,
      queue: null,
      next: null
    };
    return st === null ? Ne.memoizedState = st = e : st = st.next = e, st;
  }
  function nt() {
    if (Ze === null) {
      var e = Ne.alternate;
      e = e !== null ? e.memoizedState : null;
    } else e = Ze.next;
    var t = st === null ? Ne.memoizedState : st.next;
    if (t !== null)
      st = t, Ze = e;
    else {
      if (e === null)
        throw Ne.alternate === null ? Error(c(467)) : Error(c(310));
      Ze = e, e = {
        memoizedState: Ze.memoizedState,
        baseState: Ze.baseState,
        baseQueue: Ze.baseQueue,
        queue: Ze.queue,
        next: null
      }, st === null ? Ne.memoizedState = st = e : st = st.next = e;
    }
    return st;
  }
  function uo() {
    return { lastEffect: null, events: null, stores: null, memoCache: null };
  }
  function Ui(e) {
    var t = Di;
    return Di += 1, Nn === null && (Nn = []), e = Cg(Nn, e, t), t = Ne, (st === null ? t.memoizedState : st.next) === null && (t = t.alternate, W.H = t === null || t.memoizedState === null ? Sh : Eh), e;
  }
  function fo(e) {
    if (e !== null && typeof e == "object") {
      if (typeof e.then == "function") return Ui(e);
      if (e.$$typeof === F) return;
      if (e.$$typeof === se) return bt(e);
    }
    throw Error(c(438, String(e)));
  }
  function Bc(e) {
    var t = null, l = Ne.updateQueue;
    if (l !== null && (t = l.memoCache), t == null) {
      var a = Ne.alternate;
      a !== null && (a = a.updateQueue, a !== null && (a = a.memoCache, a != null && (t = {
        data: a.data.map(function(n) {
          return n.slice();
        }),
        index: 0
      })));
    }
    if (t == null && (t = { data: [], index: 0 }), l === null && (l = uo(), Ne.updateQueue = l), l.memoCache = t, l = t.data[t.index], l === void 0)
      for (l = t.data[t.index] = Array(e), a = 0; a < e; a++)
        l[a] = He;
    return t.index++, l;
  }
  function Yl(e, t) {
    return typeof t == "function" ? t(e) : t;
  }
  function go(e) {
    var t = nt();
    return kc(t, Ze, e);
  }
  function kc(e, t, l) {
    var a = e.queue;
    if (a === null) throw Error(c(311));
    a.lastRenderedReducer = l;
    var n = e.baseQueue, i = a.pending;
    if (i !== null) {
      if (n !== null) {
        var d = n.next;
        n.next = i.next, i.next = d;
      }
      t.baseQueue = n = i, a.pending = null;
    }
    if (i = e.baseState, n === null) e.memoizedState = i;
    else {
      t = n.next;
      var b = d = null, M = null, k = t, Q = !1;
      do {
        var te = k.lane & -536870913;
        if (te !== k.lane ? (Le & te) === te : (Gl & te) === te) {
          var H = k.revertLane;
          if (H === 0)
            M !== null && (M = M.next = {
              lane: 0,
              revertLane: 0,
              gesture: null,
              action: k.action,
              hasEagerState: k.hasEagerState,
              eagerState: k.eagerState,
              next: null
            }), te === qa && (Q = !0);
          else if ((Gl & H) === H) {
            k = k.next, H === qa && (Q = !0);
            continue;
          } else
            te = {
              lane: 0,
              revertLane: k.revertLane,
              gesture: null,
              action: k.action,
              hasEagerState: k.hasEagerState,
              eagerState: k.eagerState,
              next: null
            }, M === null ? (b = M = te, d = i) : M = M.next = te, Ne.lanes |= H, fa |= H;
          te = k.action, $a && l(i, te), i = k.hasEagerState ? k.eagerState : l(i, te);
        } else
          H = {
            lane: te,
            revertLane: k.revertLane,
            gesture: k.gesture,
            action: k.action,
            hasEagerState: k.hasEagerState,
            eagerState: k.eagerState,
            next: null
          }, M === null ? (b = M = H, d = i) : M = M.next = H, Ne.lanes |= te, fa |= te;
        k = k.next;
      } while (k !== null && k !== t);
      if (M === null ? d = i : M.next = b, !Yt(i, e.memoizedState) && (ct = !0, Q && (l = Tn, l !== null)))
        throw l;
      e.memoizedState = i, e.baseState = d, e.baseQueue = M, a.lastRenderedState = i;
    }
    return n === null && (a.lanes = 0), [e.memoizedState, a.dispatch];
  }
  function qc(e) {
    var t = nt(), l = t.queue;
    if (l === null) throw Error(c(311));
    l.lastRenderedReducer = e;
    var a = l.dispatch, n = l.pending, i = t.memoizedState;
    if (n !== null) {
      l.pending = null;
      var d = n = n.next;
      do
        i = e(i, d.action), d = d.next;
      while (d !== n);
      Yt(i, t.memoizedState) || (ct = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), l.lastRenderedState = i;
    }
    return [i, a];
  }
  function Yg(e, t, l) {
    var a = Ne, n = nt(), i = Oe;
    if (i) {
      if (l === void 0) throw Error(c(407));
      l = l();
    } else l = t();
    var d = !Yt(
      (Ze || n).memoizedState,
      l
    );
    if (d && (n.memoizedState = l, ct = !0), n = n.queue, Xc($g.bind(null, a, n, e), [
      e
    ]), e = n.getSnapshot !== t || d || st !== null && (st.memoizedState.tag & 1) !== 0, An(
      e ? 9 : 8,
      { destroy: void 0 },
      Vg.bind(null, a, n, l, t),
      null
    ), e) {
      if (a.flags |= 2048, Je === null) throw Error(c(349));
      i || (Gl & 127) !== 0 || Xg(a, t, l);
    }
    return l;
  }
  function Xg(e, t, l) {
    e.flags |= 16384, e = { getSnapshot: t, value: l }, t = Ne.updateQueue, t === null ? (t = uo(), Ne.updateQueue = t, t.stores = [e]) : (l = t.stores, l === null ? t.stores = [e] : l.push(e));
  }
  function Vg(e, t, l, a) {
    t.value = l, t.getSnapshot = a, Qg(t) && Zg(e);
  }
  function $g(e, t, l) {
    return l(function() {
      Qg(t) && Zg(e);
    });
  }
  function Qg(e) {
    var t = e.getSnapshot;
    e = e.value;
    try {
      var l = t();
      return !Yt(e, l);
    } catch {
      return !0;
    }
  }
  function Zg(e) {
    var t = Da(e, 2);
    t !== null && Ut(t, e, 2);
  }
  function Gc(e) {
    var t = Mt();
    if (typeof e == "function") {
      var l = e;
      if (e = l(), $a) {
        Jl(!0);
        try {
          l();
        } finally {
          Jl(!1);
        }
      }
    }
    return t.memoizedState = t.baseState = e, t.queue = {
      pending: null,
      lanes: 0,
      dispatch: null,
      lastRenderedReducer: Yl,
      lastRenderedState: e
    }, t;
  }
  function Kg(e, t, l, a) {
    return e.baseState = l, kc(
      e,
      Ze,
      typeof a == "function" ? a : Yl
    );
  }
  function Cb(e, t, l, a, n) {
    if (mo(e)) throw Error(c(485));
    if (e = t.action, e !== null) {
      var i = {
        payload: n,
        action: e,
        next: null,
        isTransition: !0,
        status: "pending",
        value: null,
        reason: null,
        listeners: [],
        then: function(d) {
          i.listeners.push(d);
        }
      };
      W.T !== null ? l(!0) : i.isTransition = !1, a(i), l = t.pending, l === null ? (i.next = t.pending = i, Jg(t, i)) : (i.next = l.next, t.pending = l.next = i);
    }
  }
  function Jg(e, t) {
    var l = t.action, a = t.payload, n = e.state;
    if (t.isTransition) {
      var i = W.T, d = {};
      d.types = i !== null ? i.types : null, W.T = d;
      try {
        var b = l(n, a), M = W.S;
        M !== null && M(d, b), Fg(e, t, b);
      } catch (k) {
        Yc(e, t, k);
      } finally {
        i !== null && d.types !== null && (i.types = d.types), W.T = i;
      }
    } else
      try {
        i = l(n, a), Fg(e, t, i);
      } catch (k) {
        Yc(e, t, k);
      }
  }
  function Fg(e, t, l) {
    l !== null && typeof l == "object" && typeof l.then == "function" ? l.then(
      function(a) {
        Wg(e, t, a);
      },
      function(a) {
        return Yc(e, t, a);
      }
    ) : Wg(e, t, l);
  }
  function Wg(e, t, l) {
    t.status = "fulfilled", t.value = l, Ig(t), e.state = l, t = e.pending, t !== null && (l = t.next, l === t ? e.pending = null : (l = l.next, t.next = l, Jg(e, l)));
  }
  function Yc(e, t, l) {
    var a = e.pending;
    if (e.pending = null, a !== null) {
      a = a.next;
      do
        t.status = "rejected", t.reason = l, Ig(t), t = t.next;
      while (t !== a);
    }
    e.action = null;
  }
  function Ig(e) {
    e = e.listeners;
    for (var t = 0; t < e.length; t++) (0, e[t])();
  }
  function Pg(e, t) {
    return t;
  }
  function eh(e, t) {
    if (Oe) {
      var l = Je.formState;
      if (l !== null) {
        e: {
          var a = Ne;
          if (Oe) {
            if (Fe) {
              t: {
                for (var n = Fe, i = ll; n.nodeType !== 8; ) {
                  if (!i) {
                    n = null;
                    break t;
                  }
                  if (n = nl(
                    n.nextSibling
                  ), n === null) {
                    n = null;
                    break t;
                  }
                }
                i = n.data, n = i === "F!" || i === "F" ? n : null;
              }
              if (n) {
                Fe = nl(
                  n.nextSibling
                ), a = n.data === "F!";
                break e;
              }
            }
            ea(a);
          }
          a = !1;
        }
        a && (t = l[0]);
      }
    }
    return l = Mt(), l.memoizedState = l.baseState = t, a = {
      pending: null,
      lanes: 0,
      dispatch: null,
      lastRenderedReducer: Pg,
      lastRenderedState: t
    }, l.queue = a, l = yh.bind(
      null,
      Ne,
      a
    ), a.dispatch = l, a = Gc(!1), i = Kc.bind(
      null,
      Ne,
      !1,
      a.queue
    ), a = Mt(), n = {
      state: t,
      dispatch: null,
      action: e,
      pending: null
    }, a.queue = n, l = Cb.bind(
      null,
      Ne,
      n,
      i,
      l
    ), n.dispatch = l, a.memoizedState = e, [t, l, !1];
  }
  function th(e) {
    var t = nt();
    return lh(t, Ze, e);
  }
  function lh(e, t, l) {
    if (t = kc(
      e,
      t,
      Pg
    )[0], e = go(Yl)[0], typeof t == "object" && t !== null && typeof t.then == "function")
      try {
        var a = Ui(t);
      } catch (d) {
        throw d === _n ? lo : d;
      }
    else a = t;
    t = nt();
    var n = t.queue, i = n.dispatch;
    return l !== t.memoizedState && (Ne.flags |= 2048, An(
      9,
      { destroy: void 0 },
      jb.bind(null, n, l),
      null
    )), [a, i, e];
  }
  function jb(e, t) {
    e.action = t;
  }
  function ah(e) {
    var t = nt(), l = Ze;
    if (l !== null)
      return lh(t, l, e);
    nt(), t = t.memoizedState, l = nt();
    var a = l.queue.dispatch;
    return l.memoizedState = e, [t, a, !1];
  }
  function An(e, t, l, a) {
    return e = { tag: e, create: l, deps: a, inst: t, next: null }, t = Ne.updateQueue, t === null && (t = uo(), Ne.updateQueue = t), l = t.lastEffect, l === null ? t.lastEffect = e.next = e : (a = l.next, l.next = e, e.next = a, t.lastEffect = e), e;
  }
  function nh() {
    return nt().memoizedState;
  }
  function ho(e, t, l, a) {
    var n = Mt();
    Ne.flags |= e, n.memoizedState = An(
      1 | t,
      { destroy: void 0 },
      l,
      a === void 0 ? null : a
    );
  }
  function po(e, t, l, a) {
    var n = nt();
    a = a === void 0 ? null : a;
    var i = n.memoizedState.inst;
    Ze !== null && a !== null && Oc(a, Ze.memoizedState.deps) ? n.memoizedState = An(t, i, l, a) : (Ne.flags |= e, n.memoizedState = An(
      1 | t,
      i,
      l,
      a
    ));
  }
  function ih(e, t) {
    ho(8390656, 8, e, t);
  }
  function Xc(e, t) {
    po(2048, 8, e, t);
  }
  function Ob(e) {
    Ne.flags |= 4;
    var t = Ne.updateQueue;
    if (t === null)
      t = uo(), Ne.updateQueue = t, t.events = [e];
    else {
      var l = t.events;
      l === null ? t.events = [e] : l.push(e);
    }
  }
  function rh(e) {
    var t = nt().memoizedState;
    return Ob({ ref: t, nextImpl: e }), function() {
      if ((Ge & 2) !== 0) throw Error(c(440));
      return t.impl.apply(void 0, arguments);
    };
  }
  function oh(e, t) {
    return po(4, 2, e, t);
  }
  function sh(e, t) {
    return po(4, 4, e, t);
  }
  function ch(e, t) {
    if (typeof t == "function") {
      e = e();
      var l = t(e);
      return function() {
        typeof l == "function" ? l() : t(null);
      };
    }
    if (t != null)
      return e = e(), t.current = e, function() {
        t.current = null;
      };
  }
  function uh(e, t, l) {
    l = l != null ? l.concat([e]) : null, po(4, 4, ch.bind(null, t, e), l);
  }
  function Vc() {
  }
  function dh(e, t) {
    var l = nt();
    t = t === void 0 ? null : t;
    var a = l.memoizedState;
    return t !== null && Oc(t, a[1]) ? a[0] : (l.memoizedState = [e, t], e);
  }
  function fh(e, t) {
    var l = nt();
    t = t === void 0 ? null : t;
    var a = l.memoizedState;
    if (t !== null && Oc(t, a[1]))
      return a[0];
    if (a = e(), $a) {
      Jl(!0);
      try {
        e();
      } finally {
        Jl(!1);
      }
    }
    return l.memoizedState = [a, t], a;
  }
  function $c(e, t, l) {
    return l === void 0 || (Gl & 1073741824) !== 0 && (Le & 261930) === 0 ? e.memoizedState = t : (e.memoizedState = l, e = S0(), Ne.lanes |= e, fa |= e, l);
  }
  function gh(e, t, l, a) {
    return Yt(l, t) ? l : ra.current !== null ? (e = $c(e, l, a), Yt(e, t) || (ct = !0), e) : (Gl & 106) === 0 || (Gl & 1073741824) !== 0 && (Le & 261930) === 0 ? (ct = !0, e.memoizedState = l) : (e = S0(), Ne.lanes |= e, fa |= e, t);
  }
  function hh(e, t, l, a, n) {
    var i = ce.p;
    ce.p = i !== 0 && 8 > i ? i : 8;
    var d = W.T, b = {};
    b.types = d !== null ? d.types : null, W.T = b, Kc(e, !1, t, l);
    try {
      var M = n(), k = W.S;
      if (k !== null && k(b, M), M !== null && typeof M == "object" && typeof M.then == "function") {
        var Q = Nb(
          M,
          a
        );
        Hi(
          e,
          t,
          Q,
          Zt(e)
        );
      } else
        Hi(
          e,
          t,
          a,
          Zt(e)
        );
    } catch (te) {
      Hi(
        e,
        t,
        { then: function() {
        }, status: "rejected", reason: te },
        Zt()
      );
    } finally {
      ce.p = i, d !== null && b.types !== null && (d.types = b.types), W.T = d;
    }
  }
  function Db() {
  }
  function Qc(e, t, l, a) {
    if (e.tag !== 5) throw Error(c(476));
    var n = ph(e).queue;
    hh(
      e,
      n,
      t,
      xe,
      l === null ? Db : function() {
        return mh(e), l(a);
      }
    );
  }
  function ph(e) {
    var t = e.memoizedState;
    if (t !== null) return t;
    t = {
      memoizedState: xe,
      baseState: xe,
      baseQueue: null,
      queue: {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: Yl,
        lastRenderedState: xe
      },
      next: null
    };
    var l = {};
    return t.next = {
      memoizedState: l,
      baseState: l,
      baseQueue: null,
      queue: {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: Yl,
        lastRenderedState: l
      },
      next: null
    }, e.memoizedState = t, e = e.alternate, e !== null && (e.memoizedState = t), t;
  }
  function mh(e) {
    var t = ph(e);
    t.next === null && (t = e.alternate.memoizedState), Hi(
      e,
      t.next.queue,
      {},
      Zt()
    );
  }
  function Zc() {
    return bt(Kn);
  }
  function vh() {
    return nt().memoizedState;
  }
  function bh() {
    return nt().memoizedState;
  }
  function Ub(e) {
    for (var t = e.return; t !== null; ) {
      switch (t.tag) {
        case 24:
        case 3:
          var l = Zt();
          e = na(l);
          var a = ia(t, e, l);
          a !== null && (Ut(a, t, l), Ri(a, t, l)), t = { cache: wc() }, e.payload = t;
          return;
      }
      t = t.return;
    }
  }
  function Hb(e, t, l) {
    var a = Zt();
    l = {
      lane: a,
      revertLane: 0,
      gesture: null,
      action: l,
      hasEagerState: !1,
      eagerState: null,
      next: null
    }, mo(e) ? xh(t, l) : (l = fc(e, t, l, a), l !== null && (Ut(l, e, a), wh(l, t, a)));
  }
  function yh(e, t, l) {
    var a = Zt();
    Hi(e, t, l, a);
  }
  function Hi(e, t, l, a) {
    var n = {
      lane: a,
      revertLane: 0,
      gesture: null,
      action: l,
      hasEagerState: !1,
      eagerState: null,
      next: null
    };
    if (mo(e)) xh(t, n);
    else {
      var i = e.alternate;
      if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null))
        try {
          var d = t.lastRenderedState, b = i(d, l);
          if (n.hasEagerState = !0, n.eagerState = b, Yt(b, d))
            return Qr(e, t, n, 0), Je === null && $r(), !1;
        } catch {
        }
      if (l = fc(e, t, n, a), l !== null)
        return Ut(l, e, a), wh(l, t, a), !0;
    }
    return !1;
  }
  function Kc(e, t, l, a) {
    if (a = {
      lane: 2,
      revertLane: Bu(),
      gesture: null,
      action: a,
      hasEagerState: !1,
      eagerState: null,
      next: null
    }, mo(e)) {
      if (t) throw Error(c(479));
    } else
      t = fc(
        e,
        l,
        a,
        2
      ), t !== null && Ut(t, e, 2);
  }
  function mo(e) {
    var t = e.alternate;
    return e === Ne || t !== null && t === Ne;
  }
  function xh(e, t) {
    zn = so = !0;
    var l = e.pending;
    l === null ? t.next = t : (t.next = l.next, l.next = t), e.pending = t;
  }
  function wh(e, t, l) {
    if ((l & 4194048) !== 0) {
      var a = t.lanes;
      a &= e.pendingLanes, l |= a, t.lanes = l, Sf(e, l);
    }
  }
  var vo = {
    readContext: bt,
    use: fo,
    useCallback: et,
    useContext: et,
    useEffect: et,
    useImperativeHandle: et,
    useLayoutEffect: et,
    useInsertionEffect: et,
    useMemo: et,
    useReducer: et,
    useRef: et,
    useState: et,
    useDebugValue: et,
    useDeferredValue: et,
    useTransition: et,
    useSyncExternalStore: et,
    useId: et,
    useHostTransitionStatus: et,
    useFormState: et,
    useActionState: et,
    useOptimistic: et,
    useMemoCache: et,
    useCacheRefresh: et,
    useEffectEvent: et
  }, Sh = {
    readContext: bt,
    use: fo,
    useCallback: function(e, t) {
      return Mt().memoizedState = [
        e,
        t === void 0 ? null : t
      ], e;
    },
    useContext: bt,
    useEffect: ih,
    useImperativeHandle: function(e, t, l) {
      l = l != null ? l.concat([e]) : null, ho(
        4194308,
        4,
        ch.bind(null, t, e),
        l
      );
    },
    useLayoutEffect: function(e, t) {
      return ho(4194308, 4, e, t);
    },
    useInsertionEffect: function(e, t) {
      ho(4, 2, e, t);
    },
    useMemo: function(e, t) {
      var l = Mt();
      t = t === void 0 ? null : t;
      var a = e();
      if ($a) {
        Jl(!0);
        try {
          e();
        } finally {
          Jl(!1);
        }
      }
      return l.memoizedState = [a, t], a;
    },
    useReducer: function(e, t, l) {
      var a = Mt();
      if (l !== void 0) {
        var n = l(t);
        if ($a) {
          Jl(!0);
          try {
            l(t);
          } finally {
            Jl(!1);
          }
        }
      } else n = t;
      return a.memoizedState = a.baseState = n, e = {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: e,
        lastRenderedState: n
      }, a.queue = e, e = e.dispatch = Hb.bind(
        null,
        Ne,
        e
      ), [a.memoizedState, e];
    },
    useRef: function(e) {
      var t = Mt();
      return e = { current: e }, t.memoizedState = e;
    },
    useState: function(e) {
      e = Gc(e);
      var t = e.queue, l = yh.bind(null, Ne, t);
      return t.dispatch = l, [e.memoizedState, l];
    },
    useDebugValue: Vc,
    useDeferredValue: function(e, t) {
      var l = Mt();
      return $c(l, e, t);
    },
    useTransition: function() {
      var e = Gc(!1);
      return e = hh.bind(
        null,
        Ne,
        e.queue,
        !0,
        !1
      ), Mt().memoizedState = e, [!1, e];
    },
    useSyncExternalStore: function(e, t, l) {
      var a = Ne, n = Mt();
      if (Oe) {
        if (l === void 0)
          throw Error(c(407));
        l = l();
      } else {
        if (l = t(), Je === null)
          throw Error(c(349));
        (Le & 127) !== 0 || Xg(a, t, l);
      }
      n.memoizedState = l;
      var i = { value: l, getSnapshot: t };
      return n.queue = i, ih($g.bind(null, a, i, e), [
        e
      ]), a.flags |= 2048, An(
        9,
        { destroy: void 0 },
        Vg.bind(
          null,
          a,
          i,
          l,
          t
        ),
        null
      ), l;
    },
    useId: function() {
      var e = Mt(), t = Je.identifierPrefix;
      if (Oe) {
        var l = bl, a = vl;
        l = (a & ~(1 << 32 - qt(a) - 1)).toString(32) + l, t = "_" + t + "R_" + l, l = co++, 0 < l && (t += "H" + l.toString(32)), t += "_";
      } else
        l = Ab++, t = "_" + t + "r_" + l.toString(32) + "_";
      return e.memoizedState = t;
    },
    useHostTransitionStatus: Zc,
    useFormState: eh,
    useActionState: eh,
    useOptimistic: function(e) {
      var t = Mt();
      t.memoizedState = t.baseState = e;
      var l = {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: null,
        lastRenderedState: null
      };
      return t.queue = l, t = Kc.bind(
        null,
        Ne,
        !0,
        l
      ), l.dispatch = t, [e, t];
    },
    useMemoCache: Bc,
    useCacheRefresh: function() {
      return Mt().memoizedState = Ub.bind(
        null,
        Ne
      );
    },
    useEffectEvent: function(e) {
      var t = Mt(), l = { impl: e };
      return t.memoizedState = l, function() {
        if ((Ge & 2) !== 0)
          throw Error(c(440));
        return l.impl.apply(void 0, arguments);
      };
    }
  }, Eh = {
    readContext: bt,
    use: fo,
    useCallback: dh,
    useContext: bt,
    useEffect: Xc,
    useImperativeHandle: uh,
    useInsertionEffect: oh,
    useLayoutEffect: sh,
    useMemo: fh,
    useReducer: go,
    useRef: nh,
    useState: function() {
      return go(Yl);
    },
    useDebugValue: Vc,
    useDeferredValue: function(e, t) {
      var l = nt();
      return gh(
        l,
        Ze.memoizedState,
        e,
        t
      );
    },
    useTransition: function() {
      var e = go(Yl)[0], t = nt().memoizedState;
      return [
        typeof e == "boolean" ? e : Ui(e),
        t
      ];
    },
    useSyncExternalStore: Yg,
    useId: vh,
    useHostTransitionStatus: Zc,
    useFormState: th,
    useActionState: th,
    useOptimistic: function(e, t) {
      var l = nt();
      return Kg(l, Ze, e, t);
    },
    useMemoCache: Bc,
    useCacheRefresh: bh,
    useEffectEvent: rh
  }, Lb = {
    readContext: bt,
    use: fo,
    useCallback: dh,
    useContext: bt,
    useEffect: Xc,
    useImperativeHandle: uh,
    useInsertionEffect: oh,
    useLayoutEffect: sh,
    useMemo: fh,
    useReducer: qc,
    useRef: nh,
    useState: function() {
      return qc(Yl);
    },
    useDebugValue: Vc,
    useDeferredValue: function(e, t) {
      var l = nt();
      return Ze === null ? $c(l, e, t) : gh(
        l,
        Ze.memoizedState,
        e,
        t
      );
    },
    useTransition: function() {
      var e = qc(Yl)[0], t = nt().memoizedState;
      return [
        typeof e == "boolean" ? e : Ui(e),
        t
      ];
    },
    useSyncExternalStore: Yg,
    useId: vh,
    useHostTransitionStatus: Zc,
    useFormState: ah,
    useActionState: ah,
    useOptimistic: function(e, t) {
      var l = nt();
      return Ze !== null ? Kg(l, Ze, e, t) : (l.baseState = e, [e, l.queue.dispatch]);
    },
    useMemoCache: Bc,
    useCacheRefresh: bh,
    useEffectEvent: rh
  };
  function Jc(e, t, l, a) {
    t = e.memoizedState, l = l(a, t), l = l == null ? t : _({}, t, l), e.memoizedState = l, e.lanes === 0 && (e.updateQueue.baseState = l);
  }
  var Fc = {
    enqueueSetState: function(e, t, l) {
      e = e._reactInternals;
      var a = Zt(), n = na(a);
      n.payload = t, l != null && (n.callback = l), t = ia(e, n, a), t !== null && (Ut(t, e, a), Ri(t, e, a));
    },
    enqueueReplaceState: function(e, t, l) {
      e = e._reactInternals;
      var a = Zt(), n = na(a);
      n.tag = 1, n.payload = t, l != null && (n.callback = l), t = ia(e, n, a), t !== null && (Ut(t, e, a), Ri(t, e, a));
    },
    enqueueForceUpdate: function(e, t) {
      e = e._reactInternals;
      var l = Zt(), a = na(l);
      a.tag = 2, t != null && (a.callback = t), t = ia(e, a, l), t !== null && (Ut(t, e, l), Ri(t, e, l));
    }
  };
  function Th(e, t, l, a, n, i, d) {
    return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(a, i, d) : t.prototype && t.prototype.isPureReactComponent ? !Si(l, a) || !Si(n, i) : !0;
  }
  function _h(e, t, l, a) {
    e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(l, a), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(l, a), t.state !== e && Fc.enqueueReplaceState(t, t.state, null);
  }
  function Qa(e, t) {
    var l = t;
    if ("ref" in t) {
      l = {};
      for (var a in t)
        a !== "ref" && (l[a] = t[a]);
    }
    if (e = e.defaultProps) {
      l === t && (l = _({}, l));
      for (var n in e)
        l[n] === void 0 && (l[n] = e[n]);
    }
    return l;
  }
  function Mh(e) {
    Vr(e);
  }
  function zh(e) {
    console.error(e);
  }
  function Nh(e) {
    Vr(e);
  }
  function bo(e, t) {
    try {
      var l = e.onUncaughtError;
      l(t.value, { componentStack: t.stack });
    } catch (a) {
      setTimeout(function() {
        throw a;
      });
    }
  }
  function Ah(e, t, l) {
    try {
      var a = e.onCaughtError;
      a(l.value, {
        componentStack: l.stack,
        errorBoundary: t.tag === 1 ? t.stateNode : null
      });
    } catch (n) {
      setTimeout(function() {
        throw n;
      });
    }
  }
  function Wc(e, t, l) {
    return l = na(l), l.tag = 3, l.payload = { element: null }, l.callback = function() {
      bo(e, t);
    }, l;
  }
  function Rh(e) {
    return e = na(e), e.tag = 3, e;
  }
  function Ch(e, t, l, a) {
    var n = l.type.getDerivedStateFromError;
    if (typeof n == "function") {
      var i = a.value;
      e.payload = function() {
        return n(i);
      }, e.callback = function() {
        Ah(t, l, a);
      };
    }
    var d = l.stateNode;
    d !== null && typeof d.componentDidCatch == "function" && (e.callback = function() {
      Ah(t, l, a), typeof n != "function" && (ga === null ? ga = /* @__PURE__ */ new Set([this]) : ga.add(this));
      var b = a.stack;
      this.componentDidCatch(a.value, {
        componentStack: b !== null ? b : ""
      });
    });
  }
  function Bb(e, t, l, a, n) {
    if (l.flags |= 32768, a !== null && typeof a == "object" && typeof a.then == "function") {
      if (t = l.alternate, t !== null && Ba(
        t,
        l,
        n,
        !0
      ), l = yt.current, l !== null) {
        switch (l.tag) {
          case 31:
          case 13:
          case 19:
            return Tt === null ? ko() : l.alternate === null && tt === 0 && (tt = 3), l.flags &= -257, l.flags |= 65536, l.lanes = n, a === ao ? l.flags |= 16384 : (t = l.updateQueue, t === null ? l.updateQueue = /* @__PURE__ */ new Set([a]) : t.add(a), Uu(e, a, n)), !1;
          case 22:
            return l.flags |= 65536, a === ao ? l.flags |= 16384 : (t = l.updateQueue, t === null ? (t = {
              transitions: null,
              markerInstances: null,
              retryQueue: /* @__PURE__ */ new Set([a])
            }, l.updateQueue = t) : (l = t.retryQueue, l === null ? t.retryQueue = /* @__PURE__ */ new Set([a]) : l.add(a)), Uu(e, a, n)), !1;
        }
        throw Error(c(435, l.tag));
      }
      return Uu(e, a, n), ko(), !1;
    }
    if (Oe)
      return t = yt.current, t !== null ? ((t.flags & 65536) === 0 && (t.flags |= 256), t.flags |= 65536, t.lanes = n, a !== vc && (e = Error(c(422), { cause: a }), _i(Pt(e, l)))) : (a !== vc && (t = Error(c(423), {
        cause: a
      }), _i(
        Pt(t, l)
      )), e = e.current.alternate, e.flags |= 65536, n &= -n, e.lanes |= n, a = Pt(a, l), n = Wc(
        e.stateNode,
        a,
        n
      ), zc(e, n), tt !== 4 && (tt = 2)), !1;
    var i = Error(c(520), { cause: a });
    if (i = Pt(i, l), Vi === null ? Vi = [i] : Vi.push(i), tt !== 4 && (tt = 2), t === null) return !0;
    a = Pt(a, l), l = t;
    do {
      switch (l.tag) {
        case 3:
          return l.flags |= 65536, e = n & -n, l.lanes |= e, e = Wc(l.stateNode, a, e), zc(l, e), !1;
        case 1:
          if (t = l.type, i = l.stateNode, (l.flags & 128) === 0 && (typeof t.getDerivedStateFromError == "function" || i !== null && typeof i.componentDidCatch == "function" && (ga === null || !ga.has(i))))
            return l.flags |= 65536, n &= -n, l.lanes |= n, n = Rh(n), Ch(
              n,
              e,
              l,
              a
            ), zc(l, n), !1;
          break;
        case 22:
          if (l.memoizedState !== null)
            return l.flags |= 65536, !1;
      }
      l = l.return;
    } while (l !== null);
    return !1;
  }
  var Ic = Error(c(461)), ct = !1;
  function dt(e, t, l, a) {
    t.child = e === null ? Ug(t, null, l, a) : Va(
      t,
      e.child,
      l,
      a
    );
  }
  function jh(e, t, l, a, n) {
    l = l.render;
    var i = t.ref;
    if ("ref" in a) {
      var d = {};
      for (var b in a)
        b !== "ref" && (d[b] = a[b]);
    } else d = a;
    return ka(t), a = Dc(
      e,
      t,
      l,
      d,
      i,
      n
    ), b = Uc(), e !== null && !ct ? (Hc(e, t, n), Xl(e, t, n)) : (Oe && b && Fr(t), t.flags |= 1, dt(e, t, a, n), t.child);
  }
  function Oh(e, t, l, a, n) {
    if (e === null) {
      var i = l.type;
      return typeof i == "function" && !gc(i) && i.defaultProps === void 0 && l.compare === null ? (t.tag = 15, t.type = i, Dh(
        e,
        t,
        i,
        a,
        n
      )) : (e = Kr(
        l.type,
        null,
        a,
        t,
        t.mode,
        n
      ), e.ref = t.ref, e.return = t, t.child = e);
    }
    if (i = e.child, !ru(e, n)) {
      var d = i.memoizedProps;
      if (l = l.compare, l = l !== null ? l : Si, l(d, a) && e.ref === t.ref)
        return Xl(e, t, n);
    }
    return t.flags |= 1, e = Ll(i, a), e.ref = t.ref, e.return = t, t.child = e;
  }
  function Dh(e, t, l, a, n) {
    if (e !== null) {
      var i = e.memoizedProps;
      if (Si(i, a) && e.ref === t.ref)
        if (ct = !1, t.pendingProps = a = i, ru(e, n))
          (e.flags & 131072) !== 0 && (ct = !0);
        else
          return t.lanes = e.lanes, Xl(e, t, n);
    }
    return Pc(
      e,
      t,
      l,
      a,
      n
    );
  }
  function Uh(e, t, l, a) {
    var n = a.children, i = e !== null ? e.memoizedState : null;
    if (e === null && t.stateNode === null && (t.stateNode = {
      _visibility: 1,
      _pendingMarkers: null,
      _retryCache: null,
      _transitions: null
    }), a.mode === "hidden") {
      if ((t.flags & 128) !== 0) {
        if (i = i !== null ? i.baseLanes | l : l, e !== null) {
          for (a = t.child = e.child, n = 0; a !== null; )
            n = n | a.lanes | a.childLanes, a = a.sibling;
          a = n & ~i;
        } else a = 0, t.child = null;
        return Hh(
          e,
          t,
          i,
          l,
          a
        );
      }
      if ((l & 536870912) !== 0)
        t.memoizedState = { baseLanes: 0, cachePool: null }, e !== null && to(
          t,
          i !== null ? i.cachePool : null
        ), i !== null ? Bg(t, i) : Ac(), kg(t);
      else
        return a = t.lanes = 536870912, Hh(
          e,
          t,
          i !== null ? i.baseLanes | l : l,
          l,
          a
        );
    } else
      i !== null ? (to(t, i.cachePool), Bg(t, i), sa(), t.memoizedState = null) : (e !== null && to(t, null), Ac(), sa());
    return dt(e, t, n, l), t.child;
  }
  function Li(e, t) {
    return e !== null && e.tag === 22 || t.stateNode !== null || (t.stateNode = {
      _visibility: 1,
      _pendingMarkers: null,
      _retryCache: null,
      _transitions: null
    }), t.sibling;
  }
  function Hh(e, t, l, a, n) {
    var i = Ec();
    return i = i === null ? null : { parent: ot._currentValue, pool: i }, t.memoizedState = {
      baseLanes: l,
      cachePool: i
    }, e !== null && to(t, null), Ac(), kg(t), e !== null && Ba(e, t, a, !0), t.childLanes = n, null;
  }
  function yo(e, t) {
    return t = xo(
      { mode: t.mode, children: t.children },
      e.mode
    ), t.ref = e.ref, e.child = t, t.return = e, t;
  }
  function Lh(e, t, l) {
    return Va(t, e.child, null, l), e = yo(t, t.pendingProps), e.flags |= 2, Xt(t), t.memoizedState = null, e;
  }
  function kb(e, t, l) {
    var a = t.pendingProps, n = (t.flags & 128) !== 0;
    if (t.flags &= -129, e === null) {
      if (Oe) {
        if (a.mode === "hidden")
          return e = yo(t, a), t.lanes = 536870912, e.memoizedState = { baseLanes: 0, cachePool: null }, Li(null, e);
        if (Cc(t), (e = Fe) ? (e = cp(
          e,
          ll
        ), e = e !== null && e.data === "&" ? e : null, e !== null && (t.memoizedState = {
          dehydrated: e,
          treeContext: Il !== null ? { id: vl, overflow: bl } : null,
          retryLane: 536870912,
          hydrationErrors: null
        }, l = xg(e), l.return = t, t.child = l, gt = t, Fe = null)) : e = null, e === null) throw ea(t);
        return t.lanes = 536870912, null;
      }
      return yo(t, a);
    }
    var i = e.memoizedState;
    if (i !== null) {
      var d = i.dehydrated;
      if (Cc(t), n)
        if (t.flags & 256)
          t.flags &= -257, t = Lh(
            e,
            t,
            l
          );
        else if (t.memoizedState !== null)
          t.child = e.child, t.flags |= 128, t = null;
        else throw Error(c(558));
      else if (ct || Ba(e, t, l, !1), n = (l & e.childLanes) !== 0, ct || n) {
        if (ra.current === null) {
          if (a = Je, a !== null && (d = Ef(a, l), d !== 0 && d !== i.retryLane))
            throw i.retryLane = d, Da(e, d), Ut(a, e, d), Ic;
          ko();
        }
        t = Lh(
          e,
          t,
          l
        );
      } else
        e = i.treeContext, Fe = nl(d.nextSibling), gt = t, Oe = !0, Pl = null, ll = !1, e !== null && Eg(t, e), t = yo(t, a), t.flags |= 134221824;
      return t;
    }
    return e = Ll(e.child, {
      mode: a.mode,
      children: a.children
    }), e.ref = t.ref, t.child = e, e.return = t, e;
  }
  function Rn(e, t) {
    var l = t.ref;
    if (l === null)
      e !== null && e.ref !== null && (t.flags |= 4194816);
    else {
      if (typeof l != "function" && typeof l != "object")
        throw Error(c(284));
      (e === null || e.ref !== l) && (t.flags |= 4194816);
    }
  }
  function Pc(e, t, l, a, n) {
    return ka(t), l = Dc(
      e,
      t,
      l,
      a,
      void 0,
      n
    ), a = Uc(), e !== null && !ct ? (Hc(e, t, n), Xl(e, t, n)) : (Oe && a && Fr(t), t.flags |= 1, dt(e, t, l, n), t.child);
  }
  function Bh(e, t, l, a, n, i) {
    return ka(t), t.updateQueue = null, l = Gg(
      t,
      a,
      l,
      n
    ), qg(e), a = Uc(), e !== null && !ct ? (Hc(e, t, i), Xl(e, t, i)) : (Oe && a && Fr(t), t.flags |= 1, dt(e, t, l, i), t.child);
  }
  function kh(e, t, l, a, n) {
    if (ka(t), t.stateNode === null) {
      var i = xn, d = l.contextType;
      typeof d == "object" && d !== null && (i = bt(d)), i = new l(a, i), t.memoizedState = i.state !== null && i.state !== void 0 ? i.state : null, i.updater = Fc, t.stateNode = i, i._reactInternals = t, i = t.stateNode, i.props = a, i.state = t.memoizedState, i.refs = {}, _c(t), d = l.contextType, i.context = typeof d == "object" && d !== null ? bt(d) : xn, i.state = t.memoizedState, d = l.getDerivedStateFromProps, typeof d == "function" && (Jc(
        t,
        l,
        d,
        a
      ), i.state = t.memoizedState), typeof l.getDerivedStateFromProps == "function" || typeof i.getSnapshotBeforeUpdate == "function" || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (d = i.state, typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount(), d !== i.state && Fc.enqueueReplaceState(i, i.state, null), ji(t, a, i, n), Ci(), i.state = t.memoizedState), typeof i.componentDidMount == "function" && (t.flags |= 4194308), a = !0;
    } else if (e === null) {
      i = t.stateNode;
      var b = t.memoizedProps, M = Qa(l, b);
      i.props = M;
      var k = i.context, Q = l.contextType;
      d = xn, typeof Q == "object" && Q !== null && (d = bt(Q));
      var te = l.getDerivedStateFromProps;
      Q = typeof te == "function" || typeof i.getSnapshotBeforeUpdate == "function", b = t.pendingProps !== b, Q || typeof i.UNSAFE_componentWillReceiveProps != "function" && typeof i.componentWillReceiveProps != "function" || (b || k !== d) && _h(
        t,
        i,
        a,
        d
      ), aa = !1;
      var H = t.memoizedState;
      i.state = H, ji(t, a, i, n), Ci(), k = t.memoizedState, b || H !== k || aa ? (typeof te == "function" && (Jc(
        t,
        l,
        te,
        a
      ), k = t.memoizedState), (M = aa || Th(
        t,
        l,
        M,
        a,
        H,
        k,
        d
      )) ? (Q || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount()), typeof i.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof i.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = a, t.memoizedState = k), i.props = a, i.state = k, i.context = d, a = M) : (typeof i.componentDidMount == "function" && (t.flags |= 4194308), a = !1);
    } else {
      i = t.stateNode, Mc(e, t), d = t.memoizedProps, Q = Qa(l, d), i.props = Q, te = t.pendingProps, H = i.context, k = l.contextType, M = xn, typeof k == "object" && k !== null && (M = bt(k)), b = l.getDerivedStateFromProps, (k = typeof b == "function" || typeof i.getSnapshotBeforeUpdate == "function") || typeof i.UNSAFE_componentWillReceiveProps != "function" && typeof i.componentWillReceiveProps != "function" || (d !== te || H !== M) && _h(
        t,
        i,
        a,
        M
      ), aa = !1, H = t.memoizedState, i.state = H, ji(t, a, i, n), Ci();
      var G = t.memoizedState;
      d !== te || H !== G || aa || e !== null && e.dependencies !== null && Pr(e.dependencies) ? (typeof b == "function" && (Jc(
        t,
        l,
        b,
        a
      ), G = t.memoizedState), (Q = aa || Th(
        t,
        l,
        Q,
        a,
        H,
        G,
        M
      ) || e !== null && e.dependencies !== null && Pr(e.dependencies)) ? (k || typeof i.UNSAFE_componentWillUpdate != "function" && typeof i.componentWillUpdate != "function" || (typeof i.componentWillUpdate == "function" && i.componentWillUpdate(a, G, M), typeof i.UNSAFE_componentWillUpdate == "function" && i.UNSAFE_componentWillUpdate(
        a,
        G,
        M
      )), typeof i.componentDidUpdate == "function" && (t.flags |= 4), typeof i.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof i.componentDidUpdate != "function" || d === e.memoizedProps && H === e.memoizedState || (t.flags |= 4), typeof i.getSnapshotBeforeUpdate != "function" || d === e.memoizedProps && H === e.memoizedState || (t.flags |= 1024), t.memoizedProps = a, t.memoizedState = G), i.props = a, i.state = G, i.context = M, a = Q) : (typeof i.componentDidUpdate != "function" || d === e.memoizedProps && H === e.memoizedState || (t.flags |= 4), typeof i.getSnapshotBeforeUpdate != "function" || d === e.memoizedProps && H === e.memoizedState || (t.flags |= 1024), a = !1);
    }
    return i = a, Rn(e, t), a = (t.flags & 128) !== 0, i || a ? (i = t.stateNode, l = a && typeof l.getDerivedStateFromError != "function" ? null : i.render(), t.flags |= 1, e !== null && a ? (t.child = Va(
      t,
      e.child,
      null,
      n
    ), t.child = Va(
      t,
      null,
      l,
      n
    )) : dt(e, t, l, n), t.memoizedState = i.state, e = t.child) : e = Xl(
      e,
      t,
      n
    ), e;
  }
  function qh(e, t, l, a) {
    return Ha(), t.flags |= 256, dt(e, t, l, a), t.child;
  }
  var eu = {
    dehydrated: null,
    treeContext: null,
    retryLane: 0,
    hydrationErrors: null
  };
  function tu(e) {
    return { baseLanes: e, cachePool: Ag() };
  }
  function lu(e, t, l) {
    return e = e !== null ? e.childLanes & ~l : 0, t && (e |= Qt), e;
  }
  function Gh(e, t, l) {
    var a = t.pendingProps, n = !1, i = (t.flags & 128) !== 0, d;
    if ((d = i) || (d = e !== null && e.memoizedState === null ? !1 : (xt.current & 2) !== 0), d && (n = !0, t.flags &= -129), d = (t.flags & 32) !== 0, t.flags &= -33, e === null) {
      if (Oe) {
        if (n ? oa(t) : sa(), (e = Fe) ? (e = cp(
          e,
          ll
        ), e = e !== null && e.data !== "&" ? e : null, e !== null && (t.memoizedState = {
          dehydrated: e,
          treeContext: Il !== null ? { id: vl, overflow: bl } : null,
          retryLane: 536870912,
          hydrationErrors: null
        }, l = xg(e), l.return = t, t.child = l, gt = t, Fe = null)) : e = null, e === null) throw ea(t);
        return td(e) ? t.lanes = 32 : t.lanes = 536870912, null;
      }
      return i = a.children, a = a.fallback, n ? (sa(), n = t.mode, i = xo(
        { mode: "hidden", children: i },
        n
      ), a = Ua(
        a,
        n,
        l,
        null
      ), i.return = t, a.return = t, i.sibling = a, t.child = i, a = t.child, a.memoizedState = tu(l), a.childLanes = lu(
        e,
        d,
        l
      ), t.memoizedState = eu, Li(null, a)) : (oa(t), au(t, i));
    }
    var b = e.memoizedState;
    if (b !== null) {
      var M = b.dehydrated;
      if (M !== null)
        return qb(
          e,
          t,
          i,
          d,
          a,
          M,
          b,
          l
        );
    }
    return n ? (sa(), n = a.fallback, i = t.mode, b = e.child, M = b.sibling, a = Ll(b, {
      mode: "hidden",
      children: a.children
    }), a.subtreeFlags = b.subtreeFlags & 1206910976, M !== null ? n = Ll(M, n) : (n = Ua(
      n,
      i,
      l,
      null
    ), n.flags |= 2), n.return = t, a.return = t, a.sibling = n, t.child = a, Li(null, a), a = t.child, n = e.child.memoizedState, n === null ? n = tu(l) : (i = n.cachePool, i !== null ? (b = ot._currentValue, i = i.parent !== b ? { parent: b, pool: b } : i) : i = Ag(), n = {
      baseLanes: n.baseLanes | l,
      cachePool: i
    }), a.memoizedState = n, a.childLanes = lu(
      e,
      d,
      l
    ), t.memoizedState = eu, Li(e.child, a)) : (oa(t), l = e.child, e = l.sibling, l = Ll(l, {
      mode: "visible",
      children: a.children
    }), l.return = t, l.sibling = null, e !== null && (d = t.deletions, d === null ? (t.deletions = [e], t.flags |= 16) : d.push(e)), t.child = l, t.memoizedState = null, l);
  }
  function au(e, t) {
    return t = xo(
      { mode: "visible", children: t },
      e.mode
    ), t.return = e, e.child = t;
  }
  function xo(e, t) {
    return e = Ct(22, e, null, t), e.lanes = 0, e;
  }
  function wo(e, t, l) {
    return Va(t, e.child, null, l), e = au(
      t,
      t.pendingProps.children
    ), e.flags |= 2, t.memoizedState = null, e;
  }
  function qb(e, t, l, a, n, i, d, b) {
    if (l)
      return t.flags & 256 ? (oa(t), t.flags &= -257, wo(
        e,
        t,
        b
      )) : t.memoizedState !== null ? (sa(), t.child = e.child, t.flags |= 128, null) : (sa(), i = n.fallback, d = t.mode, n = xo(
        { mode: "visible", children: n.children },
        d
      ), i = Ua(
        i,
        d,
        b,
        null
      ), i.flags |= 2, n.return = t, i.return = t, n.sibling = i, t.child = n, Va(t, e.child, null, b), n = t.child, n.memoizedState = tu(b), n.childLanes = lu(
        e,
        a,
        b
      ), t.memoizedState = eu, Li(null, n));
    if (oa(t), td(i)) {
      if (a = i.nextSibling && i.nextSibling.dataset, a) var M = a.dgst;
      return a = M, a !== "" && (n = Error(c(419)), n.stack = "", n.digest = a, _i({ value: n, source: null, stack: null })), wo(
        e,
        t,
        b
      );
    }
    if (ct || Ba(e, t, b, !1), a = (b & e.childLanes) !== 0, ct || a) {
      if (ra.current !== null)
        return wo(
          e,
          t,
          b
        );
      if (a = Je, a !== null && (n = Ef(
        a,
        b
      ), n !== 0 && n !== d.retryLane))
        throw d.retryLane = n, Da(e, n), Ut(a, e, n), Ic;
      return ed(i) || ko(), wo(
        e,
        t,
        b
      );
    }
    return ed(i) ? (t.flags |= 192, t.child = e.child, null) : (e = d.treeContext, Fe = nl(i.nextSibling), gt = t, Oe = !0, Pl = null, ll = !1, e !== null && Eg(t, e), t = au(
      t,
      n.children
    ), t.flags |= 134221824, t);
  }
  function Yh(e, t, l) {
    e.lanes |= t;
    var a = e.alternate;
    a !== null && (a.lanes |= t), Ir(e.return, t, l);
  }
  function Xh(e) {
    for (var t = null; e !== null; ) {
      var l = e.alternate;
      l !== null && oo(l) === null && (t = e), e = e.sibling;
    }
    return t;
  }
  function So(e, t, l, a, n, i) {
    var d = e.memoizedState;
    d === null ? e.memoizedState = {
      isBackwards: t,
      rendering: null,
      renderingStartTime: 0,
      last: a,
      tail: l,
      tailMode: n,
      treeForkCount: i
    } : (d.isBackwards = t, d.rendering = null, d.renderingStartTime = 0, d.last = a, d.tail = l, d.tailMode = n, d.treeForkCount = i);
  }
  function nu(e) {
    var t = e.child;
    for (e.child = null; t !== null; ) {
      var l = t.sibling;
      t.sibling = e.child, e.child = t, t = l;
    }
  }
  function iu(e, t, l) {
    var a = t.pendingProps, n = a.revealOrder, i = a.tail;
    a = a.children;
    var d = xt.current;
    if (t.flags & 128)
      return Oi(t, d), null;
    var b = (d & 2) !== 0;
    if (b ? (d = d & 1 | 2, t.flags |= 128) : d &= 1, Oi(t, d), n === "backwards" && e !== null ? (nu(e), dt(e, t, a, l), nu(e)) : dt(e, t, a, l), a = Oe ? Ti : 0, !b && e !== null && (e.flags & 128) !== 0)
      e: for (e = t.child; e !== null; ) {
        if (e.tag === 13)
          e.memoizedState !== null && Yh(e, l, t);
        else if (e.tag === 19)
          Yh(e, l, t);
        else if (e.child !== null) {
          e.child.return = e, e = e.child;
          continue;
        }
        if (e === t) break e;
        for (; e.sibling === null; ) {
          if (e.return === null || e.return === t)
            break e;
          e = e.return;
        }
        e.sibling.return = e.return, e = e.sibling;
      }
    switch (n) {
      case "backwards":
        l = Xh(t.child), l === null ? (n = t.child, t.child = null) : (n = l.sibling, l.sibling = null, nu(t)), So(
          t,
          !0,
          n,
          null,
          i,
          a
        );
        break;
      case "unstable_legacy-backwards":
        for (l = null, n = t.child, t.child = null; n !== null; ) {
          if (e = n.alternate, e !== null && oo(e) === null) {
            t.child = n;
            break;
          }
          e = n.sibling, n.sibling = l, l = n, n = e;
        }
        So(
          t,
          !0,
          l,
          null,
          i,
          a
        );
        break;
      case "together":
        So(
          t,
          !1,
          null,
          null,
          void 0,
          a
        );
        break;
      case "independent":
        t.memoizedState = null;
        break;
      default:
        l = Xh(t.child), l === null ? (n = t.child, t.child = null) : (n = l.sibling, l.sibling = null), So(
          t,
          !1,
          n,
          l,
          i,
          a
        );
    }
    return t.child;
  }
  function Vh(e, t, l) {
    var a = t.pendingProps;
    return ta(t, t.type, a.value), dt(e, t, a.children, l), t.child;
  }
  function Xl(e, t, l) {
    if (e !== null && (t.dependencies = e.dependencies), fa |= t.lanes, (l & t.childLanes) === 0)
      if (e !== null) {
        if (Ba(
          e,
          t,
          l,
          !1
        ), (l & t.childLanes) === 0)
          return null;
      } else return null;
    if (e !== null && t.child !== e.child)
      throw Error(c(153));
    if (t.child !== null) {
      for (e = t.child, l = Ll(e, e.pendingProps), t.child = l, l.return = t; e.sibling !== null; )
        e = e.sibling, l = l.sibling = Ll(e, e.pendingProps), l.return = t;
      l.sibling = null;
    }
    return t.child;
  }
  function ru(e, t) {
    return (e.lanes & t) !== 0 ? !0 : (e = e.dependencies, !!(e !== null && Pr(e)));
  }
  function Gb(e, t, l) {
    switch (t.tag) {
      case 3:
        at(t, t.stateNode.containerInfo), ta(t, ot, e.memoizedState.cache), Ha();
        break;
      case 27:
      case 5:
        Ht(t);
        break;
      case 4:
        at(t, t.stateNode.containerInfo);
        break;
      case 10:
        ta(
          t,
          t.type,
          t.memoizedProps.value
        );
        break;
      case 31:
        if (t.memoizedState !== null)
          return t.flags |= 128, Cc(t), null;
        break;
      case 13:
        var a = t.memoizedState;
        if (a !== null) {
          if (a.dehydrated !== null)
            return oa(t), t.flags |= 128, null;
          a = Ba(
            e,
            t,
            l,
            !1
          );
          var n = t.child.childLanes;
          return a || (l & n) !== 0 ? Gh(e, t, l) : (oa(t), e = Xl(
            e,
            t,
            l
          ), e !== null ? e.sibling : null);
        }
        oa(t);
        break;
      case 19:
        if (t.flags & 128)
          return iu(
            e,
            t,
            l
          );
        if (n = (e.flags & 128) !== 0, a = (l & t.childLanes) !== 0, a || (Ba(
          e,
          t,
          l,
          !1
        ), a = (l & t.childLanes) !== 0), n) {
          if (a)
            return iu(
              e,
              t,
              l
            );
          t.flags |= 128;
        }
        if (n = t.memoizedState, n !== null && (n.rendering = null, n.tail = null, n.lastEffect = null), Oi(t, xt.current), a) break;
        return null;
      case 22:
        return t.lanes = 0, Uh(
          e,
          t,
          l,
          t.pendingProps
        );
      case 24:
        ta(t, ot, e.memoizedState.cache);
    }
    return Xl(e, t, l);
  }
  function $h(e, t, l) {
    if (e !== null)
      if (e.memoizedProps !== t.pendingProps)
        ct = !0;
      else {
        if (!ru(e, l) && (t.flags & 128) === 0)
          return ct = !1, Gb(
            e,
            t,
            l
          );
        ct = (e.flags & 131072) !== 0;
      }
    else
      ct = !1, Oe && (t.flags & 1048576) !== 0 && Sg(t, Ti, t.index);
    switch (t.lanes = 0, t.tag) {
      case 16:
        e: {
          var a = t.pendingProps;
          if (e = Ya(t.elementType), t.type = e, typeof e == "function")
            gc(e) ? (a = Qa(e, a), t.tag = 1, t = kh(
              null,
              t,
              e,
              a,
              l
            )) : (t.tag = 0, t = Pc(
              null,
              t,
              e,
              a,
              l
            ));
          else {
            if (e != null) {
              var n = e.$$typeof;
              if (n === ne) {
                t.tag = 11, t = jh(
                  null,
                  t,
                  e,
                  a,
                  l
                );
                break e;
              } else if (n === Z) {
                t.tag = 14, t = Oh(
                  null,
                  t,
                  e,
                  a,
                  l
                );
                break e;
              } else if (n === se) {
                t.tag = 10, t.type = e, t = Vh(
                  null,
                  t,
                  l
                );
                break e;
              }
            }
            throw t = K(e) || e, Error(c(306, t, ""));
          }
        }
        return t;
      case 0:
        return Pc(
          e,
          t,
          t.type,
          t.pendingProps,
          l
        );
      case 1:
        return a = t.type, n = Qa(
          a,
          t.pendingProps
        ), kh(
          e,
          t,
          a,
          n,
          l
        );
      case 3:
        e: {
          if (at(
            t,
            t.stateNode.containerInfo
          ), e === null) throw Error(c(387));
          a = t.pendingProps;
          var i = t.memoizedState;
          n = i.element, Mc(e, t), ji(t, a, null, l);
          var d = t.memoizedState;
          if (a = d.cache, ta(t, ot, a), a !== i.cache && xc(
            t,
            [ot],
            l,
            !0
          ), Ci(), a = d.element, i.isDehydrated)
            if (i = {
              element: a,
              isDehydrated: !1,
              cache: d.cache
            }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
              t = qh(
                e,
                t,
                a,
                l
              );
              break e;
            } else if (a !== n) {
              n = Pt(
                Error(c(424)),
                t
              ), _i(n), t = qh(
                e,
                t,
                a,
                l
              );
              break e;
            } else
              for (e = t.stateNode.containerInfo, e.nodeType === 9 ? e = e.body : e = e.nodeName === "HTML" ? e.ownerDocument.body : e, Fe = nl(e.firstChild), gt = t, Oe = !0, Pl = null, ll = !0, l = Ug(
                t,
                null,
                a,
                l
              ), t.child = l; l; )
                l.flags = l.flags & -3 | 134221824, l = l.sibling;
          else {
            if (Ha(), a === n) {
              t = Xl(
                e,
                t,
                l
              );
              break e;
            }
            dt(e, t, a, l);
          }
          t = t.child;
        }
        return t;
      case 26:
        return Rn(e, t), e === null ? (l = mp(
          t.type,
          null,
          t.pendingProps,
          null
        )) ? t.memoizedState = l : Oe || (t.stateNode = J0(
          t.type,
          t.pendingProps,
          _e.current,
          t
        )) : t.memoizedState = mp(
          t.type,
          e.memoizedProps,
          t.pendingProps,
          e.memoizedState
        ), null;
      case 27:
        return Ht(t), e === null && Oe && (a = t.stateNode = fp(
          t.type,
          t.pendingProps,
          _e.current
        ), gt = t, ll = !0, n = Fe, ma(t.type) ? (ld = n, Fe = nl(a.firstChild)) : Fe = n), dt(
          e,
          t,
          t.pendingProps.children,
          l
        ), Rn(e, t), e === null && (t.flags |= 4194304), t.child;
      case 5:
        return e === null && Oe && ((n = a = Fe) && (a = Uy(
          a,
          t.type,
          t.pendingProps,
          ll
        ), a !== null ? (t.stateNode = a, gt = t, Fe = nl(a.firstChild), ll = !1, n = !0) : n = !1), n || ea(t)), Ht(t), n = t.type, i = t.pendingProps, d = e !== null ? e.memoizedProps : null, a = i.children, Zu(n, i) ? a = null : d !== null && Zu(n, d) && (t.flags |= 32), t.memoizedState !== null && (n = Dc(
          e,
          t,
          Rb,
          null,
          null,
          l
        ), Kn._currentValue = n), Rn(e, t), dt(e, t, a, l), t.child;
      case 6:
        return e === null && Oe && ((e = l = Fe) && (l = Hy(
          l,
          t.pendingProps,
          ll
        ), l !== null ? (t.stateNode = l, gt = t, Fe = null, e = !0) : e = !1), e || ea(t)), null;
      case 13:
        return Gh(e, t, l);
      case 4:
        return at(
          t,
          t.stateNode.containerInfo
        ), a = t.pendingProps, e === null ? t.child = Va(
          t,
          null,
          a,
          l
        ) : dt(e, t, a, l), t.child;
      case 11:
        return jh(
          e,
          t,
          t.type,
          t.pendingProps,
          l
        );
      case 7:
        return a = t.pendingProps, Rn(e, t), dt(e, t, a, l), t.child;
      case 8:
        return dt(
          e,
          t,
          t.pendingProps.children,
          l
        ), t.child;
      case 12:
        return dt(
          e,
          t,
          t.pendingProps.children,
          l
        ), t.child;
      case 10:
        return Vh(e, t, l);
      case 9:
        return n = t.type._context, a = t.pendingProps.children, ka(t), n = bt(n), a = a(n), t.flags |= 1, dt(e, t, a, l), t.child;
      case 14:
        return Oh(
          e,
          t,
          t.type,
          t.pendingProps,
          l
        );
      case 15:
        return Dh(
          e,
          t,
          t.type,
          t.pendingProps,
          l
        );
      case 19:
        return iu(e, t, l);
      case 31:
        return kb(e, t, l);
      case 22:
        return Uh(
          e,
          t,
          l,
          t.pendingProps
        );
      case 24:
        return ka(t), a = bt(ot), e === null ? (n = Ec(), n === null && (n = Je, i = wc(), n.pooledCache = i, i.refCount++, i !== null && (n.pooledCacheLanes |= l), n = i), t.memoizedState = { parent: a, cache: n }, _c(t), ta(t, ot, n)) : ((e.lanes & l) !== 0 && (Mc(e, t), ji(t, null, null, l), Ci()), n = e.memoizedState, i = t.memoizedState, n.parent !== a ? (n = { parent: a, cache: a }, t.memoizedState = n, t.lanes === 0 && (t.memoizedState = t.updateQueue.baseState = n), ta(t, ot, a)) : (a = i.cache, ta(t, ot, a), a !== n.cache && xc(
          t,
          [ot],
          l,
          !0
        ))), dt(
          e,
          t,
          t.pendingProps.children,
          l
        ), t.child;
      case 30:
        return t.stateNode === null && (t.stateNode = {
          autoName: null,
          paired: null,
          clones: null,
          ref: null
        }), a = t.pendingProps, a.name != null && a.name !== "auto" ? t.flags |= e === null ? 18882560 : 18874368 : Oe && Fr(t), e !== null && e.memoizedProps.name !== a.name ? t.flags |= 4194816 : Rn(e, t), dt(e, t, a.children, l), t.child;
      case 29:
        throw t.pendingProps;
    }
    throw Error(c(156, t.tag));
  }
  function Vl(e) {
    e.flags |= 4;
  }
  function ou(e, t, l, a, n) {
    var i;
    if ((i = (e.mode & 32) !== 0) && (i = l === null ? xp(t, a) : xp(t, a) && (a.src !== l.src || a.srcSet !== l.srcSet)), i) {
      if (e.flags |= 16777216, (n & 335544128) === n)
        if (e.stateNode.complete) e.flags |= 8192;
        else if (M0()) e.flags |= 8192;
        else
          throw Xa = ao, Tc;
    } else e.flags &= -16777217;
  }
  function Qh(e, t) {
    if (t.type !== "stylesheet" || (t.state.loading & 4) !== 0)
      e.flags &= -16777217;
    else if (e.flags |= 16777216, !wp(t))
      if (M0()) e.flags |= 8192;
      else
        throw Xa = ao, Tc;
  }
  function Eo(e, t) {
    t !== null && (e.flags |= 4), e.flags & 16384 && (t = e.tag !== 22 ? xf() : 536870912, e.lanes |= t, Un |= t);
  }
  function Bi(e, t) {
    if (!Oe)
      switch (e.tailMode) {
        case "visible":
          break;
        case "collapsed":
          for (var l = e.tail, a = null; l !== null; )
            l.alternate !== null && (a = l), l = l.sibling;
          a === null ? t || e.tail === null ? e.tail = null : e.tail.sibling = null : a.sibling = null;
          break;
        default:
          for (t = e.tail, l = null; t !== null; )
            t.alternate !== null && (l = t), t = t.sibling;
          l === null ? e.tail = null : l.sibling = null;
      }
  }
  function We(e) {
    var t = e.alternate !== null && e.alternate.child === e.child, l = 0, a = 0;
    if (t)
      for (var n = e.child; n !== null; )
        l |= n.lanes | n.childLanes, a |= n.subtreeFlags & 1206910976, a |= n.flags & 1206910976, n.return = e, n = n.sibling;
    else
      for (n = e.child; n !== null; )
        l |= n.lanes | n.childLanes, a |= n.subtreeFlags, a |= n.flags, n.return = e, n = n.sibling;
    return e.subtreeFlags |= a, e.childLanes = l, t;
  }
  function Yb(e, t, l) {
    var a = t.pendingProps;
    switch (mc(t), t.tag) {
      case 16:
      case 15:
      case 0:
      case 11:
      case 7:
      case 8:
      case 12:
      case 9:
      case 14:
        return We(t), null;
      case 1:
        return We(t), null;
      case 3:
        return l = t.stateNode, a = null, e !== null && (a = e.memoizedState.cache), t.memoizedState.cache !== a && (t.flags |= 2048), ql(ot), rt(), l.pendingContext && (l.context = l.pendingContext, l.pendingContext = null), (e === null || e.child === null) && (En(t) ? Vl(t) : e === null || e.memoizedState.isDehydrated && (t.flags & 256) === 0 || (t.flags |= 1024, bc())), We(t), null;
      case 26:
        var n = t.type, i = t.memoizedState;
        return e === null ? (Vl(t), i !== null ? (We(t), Qh(t, i)) : (We(t), ou(
          t,
          n,
          null,
          a,
          l
        ))) : i ? i !== e.memoizedState ? (Vl(t), We(t), Qh(t, i)) : (We(t), t.flags &= -16777217) : (e = e.memoizedProps, e !== a && Vl(t), We(t), ou(
          t,
          n,
          e,
          a,
          l
        )), null;
      case 27:
        if (Rl(t), l = _e.current, n = t.type, e !== null && t.stateNode != null)
          e.memoizedProps !== a && Vl(t);
        else {
          if (!a) {
            if (t.stateNode === null)
              throw Error(c(166));
            return We(t), t.subtreeFlags &= -33554433, null;
          }
          e = lt.current, En(t) ? Tg(t) : (e = fp(n, a, l), t.stateNode = e, Vl(t));
        }
        return We(t), t.subtreeFlags &= -33554433, null;
      case 5:
        if (Rl(t), n = t.type, e !== null && t.stateNode != null)
          e.memoizedProps !== a && Vl(t);
        else {
          if (!a) {
            if (t.stateNode === null)
              throw Error(c(166));
            return We(t), t.subtreeFlags &= -33554433, null;
          }
          if (i = lt.current, En(t))
            Tg(t);
          else {
            var d = Ji(
              _e.current
            );
            switch (i) {
              case 1:
                i = d.createElementNS(
                  "http://www.w3.org/2000/svg",
                  n
                );
                break;
              case 2:
                i = d.createElementNS(
                  "http://www.w3.org/1998/Math/MathML",
                  n
                );
                break;
              default:
                switch (n) {
                  case "svg":
                    i = d.createElementNS(
                      "http://www.w3.org/2000/svg",
                      n
                    );
                    break;
                  case "math":
                    i = d.createElementNS(
                      "http://www.w3.org/1998/Math/MathML",
                      n
                    );
                    break;
                  case "script":
                    i = d.createElement("div"), i.innerHTML = "<script><\/script>", i = i.removeChild(
                      i.firstChild
                    );
                    break;
                  case "select":
                    i = typeof a.is == "string" ? d.createElement("select", {
                      is: a.is
                    }) : d.createElement("select"), a.multiple ? i.multiple = !0 : a.size && (i.size = a.size);
                    break;
                  default:
                    i = typeof a.is == "string" ? d.createElement(n, { is: a.is }) : d.createElement(n);
                }
            }
            i[vt] = t, i[Rt] = a;
            e: for (d = t.child; d !== null; ) {
              if (d.tag === 5 || d.tag === 6)
                i.appendChild(d.stateNode);
              else if (d.tag !== 4 && d.tag !== 27 && d.child !== null) {
                d.child.return = d, d = d.child;
                continue;
              }
              if (d === t) break e;
              for (; d.sibling === null; ) {
                if (d.return === null || d.return === t)
                  break e;
                d = d.return;
              }
              d.sibling.return = d.return, d = d.sibling;
            }
            t.stateNode = i;
            e: switch (St(i, n, a), n) {
              case "button":
              case "input":
              case "select":
              case "textarea":
                a = !!a.autoFocus;
                break e;
              case "img":
                a = !0;
                break e;
              default:
                a = !1;
            }
            a && Vl(t);
          }
        }
        return We(t), t.subtreeFlags &= -33554433, ou(
          t,
          t.type,
          e === null ? null : e.memoizedProps,
          t.pendingProps,
          l
        ), null;
      case 6:
        if (e && t.stateNode != null)
          e.memoizedProps !== a && Vl(t);
        else {
          if (typeof a != "string" && t.stateNode === null)
            throw Error(c(166));
          if (e = _e.current, En(t)) {
            if (e = t.stateNode, l = t.memoizedProps, a = null, n = gt, n !== null)
              switch (n.tag) {
                case 27:
                case 5:
                  a = n.memoizedProps;
              }
            e[vt] = t, e = !!(e.nodeValue === l || a !== null && a.suppressHydrationWarning === !0 || $0(e.nodeValue, l)), e || ea(t, !0);
          } else
            e = Ji(e).createTextNode(
              a
            ), e[vt] = t, t.stateNode = e;
        }
        return We(t), null;
      case 31:
        if (l = t.memoizedState, e === null || e.memoizedState !== null) {
          if (a = En(t), l !== null) {
            if (e === null) {
              if (!a) throw Error(c(318));
              if (e = t.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(557));
              e[vt] = t;
            } else
              Ha(), (t.flags & 128) === 0 && (t.memoizedState = null), t.flags |= 4;
            We(t), e = !1;
          } else
            l = bc(), e !== null && e.memoizedState !== null && (e.memoizedState.hydrationErrors = l), e = !0;
          if (!e)
            return t.flags & 256 ? (Xt(t), t) : (Xt(t), null);
          if ((t.flags & 128) !== 0)
            throw Error(c(558));
        }
        return We(t), null;
      case 13:
        if (a = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
          if (n = En(t), a !== null && a.dehydrated !== null) {
            if (e === null) {
              if (!n) throw Error(c(318));
              if (n = t.memoizedState, n = n !== null ? n.dehydrated : null, !n) throw Error(c(317));
              n[vt] = t;
            } else
              Ha(), (t.flags & 128) === 0 && (t.memoizedState = null), t.flags |= 4;
            We(t), n = !1;
          } else
            n = bc(), e !== null && e.memoizedState !== null && (e.memoizedState.hydrationErrors = n), n = !0;
          if (!n)
            return t.flags & 256 ? (Xt(t), t) : (Xt(t), null);
        }
        return Xt(t), (t.flags & 128) !== 0 ? (t.lanes = l, t) : (l = a !== null, e = e !== null && e.memoizedState !== null, l && (a = t.child, n = null, a.alternate !== null && a.alternate.memoizedState !== null && a.alternate.memoizedState.cachePool !== null && (n = a.alternate.memoizedState.cachePool.pool), i = null, a.memoizedState !== null && a.memoizedState.cachePool !== null && (i = a.memoizedState.cachePool.pool), i !== n && (a.flags |= 2048)), l !== e && l && (t.child.flags |= 8192), Eo(t, t.updateQueue), We(t), null);
      case 4:
        return rt(), e === null && Yu(t.stateNode.containerInfo), t.flags |= 67108864, We(t), null;
      case 10:
        return ql(t.type), We(t), null;
      case 19:
        if (jc(t), a = t.memoizedState, a === null) return We(t), null;
        if (n = (t.flags & 128) !== 0, i = a.rendering, i === null)
          if (n) Bi(a, !1);
          else {
            if (tt !== 0 || e !== null && (e.flags & 128) !== 0)
              for (e = t.child; e !== null; ) {
                if (i = oo(e), i !== null) {
                  for (t.flags |= 128, Bi(a, !1), e = i.updateQueue, t.updateQueue = e, Eo(t, e), t.subtreeFlags = 0, e = l, l = t.child; l !== null; )
                    yg(l, e), l = l.sibling;
                  return Oi(
                    t,
                    xt.current & 1 | 2
                  ), Oe && Bl(t, a.treeForkCount), t.child;
                }
                e = e.sibling;
              }
            a.tail !== null && Bt() > Uo && (t.flags |= 128, n = !0, Bi(a, !1), t.lanes = 4194304);
          }
        else {
          if (!n)
            if (e = oo(i), e !== null) {
              if (t.flags |= 128, n = !0, e = e.updateQueue, t.updateQueue = e, Eo(t, e), Bi(a, !0), a.tail === null && a.tailMode !== "collapsed" && a.tailMode !== "visible" && !i.alternate && !Oe)
                return We(t), null;
            } else
              2 * Bt() - a.renderingStartTime > Uo && l !== 536870912 && (t.flags |= 128, n = !0, Bi(a, !1), t.lanes = 4194304);
          a.isBackwards ? (i.sibling = t.child, t.child = i) : (e = a.last, e !== null ? e.sibling = i : t.child = i, a.last = i);
        }
        if (a.tail !== null) {
          e = a.tail;
          e: {
            for (l = e; l !== null; ) {
              if (l.alternate !== null) {
                l = !1;
                break e;
              }
              l = l.sibling;
            }
            l = !0;
          }
          return a.rendering = e, a.tail = e.sibling, a.renderingStartTime = Bt(), e.sibling = null, i = xt.current, i = n ? i & 1 | 2 : i & 1, a.tailMode === "visible" || a.tailMode === "collapsed" || !l || Oe ? Oi(t, i) : (l = i, Te(yt, t), Te(xt, l), Tt === null && (Tt = t)), Oe && Bl(t, a.treeForkCount), e;
        }
        return We(t), null;
      case 22:
      case 23:
        return Xt(t), Rc(), a = t.memoizedState !== null, e !== null ? e.memoizedState !== null !== a && (t.flags |= 8192) : a && (t.flags |= 8192), a ? (l & 536870912) !== 0 && (t.flags & 128) === 0 && (We(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : We(t), l = t.updateQueue, l !== null && Eo(t, l.retryQueue), l = null, e !== null && e.memoizedState !== null && e.memoizedState.cachePool !== null && (l = e.memoizedState.cachePool.pool), a = null, t.memoizedState !== null && t.memoizedState.cachePool !== null && (a = t.memoizedState.cachePool.pool), a !== l && (t.flags |= 2048), e !== null && ze(Ga), null;
      case 24:
        return l = null, e !== null && (l = e.memoizedState.cache), t.memoizedState.cache !== l && (t.flags |= 2048), ql(ot), We(t), null;
      case 25:
        return null;
      case 30:
        return t.flags |= 33554432, We(t), null;
    }
    throw Error(c(156, t.tag));
  }
  function Xb(e, t) {
    switch (mc(t), t.tag) {
      case 1:
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 3:
        return ql(ot), rt(), e = t.flags, (e & 65536) !== 0 && (e & 128) === 0 ? (t.flags = e & -65537 | 128, t) : null;
      case 26:
      case 27:
      case 5:
        return Rl(t), null;
      case 31:
        if (t.memoizedState !== null) {
          if (Xt(t), t.alternate === null)
            throw Error(c(340));
          Ha();
        }
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 13:
        if (Xt(t), e = t.memoizedState, e !== null && e.dehydrated !== null) {
          if (t.alternate === null)
            throw Error(c(340));
          Ha();
        }
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 19:
        return jc(t), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, e = t.memoizedState, e !== null && (e.rendering = null, e.tail = null), t.flags |= 4, t) : null;
      case 4:
        return rt(), null;
      case 10:
        return ql(t.type), null;
      case 22:
      case 23:
        return Xt(t), Rc(), e !== null && ze(Ga), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 24:
        return ql(ot), null;
      case 25:
        return null;
      default:
        return null;
    }
  }
  function Zh(e, t) {
    switch (mc(t), t.tag) {
      case 3:
        ql(ot), rt();
        break;
      case 26:
      case 27:
      case 5:
        Rl(t);
        break;
      case 4:
        rt();
        break;
      case 31:
        t.memoizedState !== null && Xt(t);
        break;
      case 13:
        Xt(t);
        break;
      case 19:
        jc(t);
        break;
      case 10:
        ql(t.type);
        break;
      case 22:
      case 23:
        Xt(t), Rc(), e !== null && ze(Ga);
        break;
      case 24:
        ql(ot);
    }
  }
  function ki(e, t) {
    try {
      var l = t.updateQueue, a = l !== null ? l.lastEffect : null;
      if (a !== null) {
        var n = a.next;
        l = n;
        do {
          if ((l.tag & e) === e) {
            a = void 0;
            var i = l.create, d = l.inst;
            a = i(), d.destroy = a;
          }
          l = l.next;
        } while (l !== n);
      }
    } catch (b) {
      Ve(t, t.return, b);
    }
  }
  function ca(e, t, l) {
    try {
      var a = t.updateQueue, n = a !== null ? a.lastEffect : null;
      if (n !== null) {
        var i = n.next;
        a = i;
        do {
          if ((a.tag & e) === e) {
            var d = a.inst, b = d.destroy;
            if (b !== void 0) {
              d.destroy = void 0, n = t;
              var M = l, k = b;
              try {
                k();
              } catch (Q) {
                Ve(
                  n,
                  M,
                  Q
                );
              }
            }
          }
          a = a.next;
        } while (a !== i);
      }
    } catch (Q) {
      Ve(t, t.return, Q);
    }
  }
  function Kh(e) {
    var t = e.updateQueue;
    if (t !== null) {
      var l = e.stateNode;
      try {
        Lg(t, l);
      } catch (a) {
        Ve(e, e.return, a);
      }
    }
  }
  function Jh(e, t, l) {
    l.props = Qa(
      e.type,
      e.memoizedProps
    ), l.state = e.memoizedState;
    try {
      l.componentWillUnmount();
    } catch (a) {
      Ve(e, t, a);
    }
  }
  function yl(e, t) {
    try {
      var l = e.ref;
      if (l !== null) {
        switch (e.tag) {
          case 26:
          case 27:
          case 5:
            var a = e.stateNode;
            break;
          case 30:
            var n = e.stateNode, i = Ul(e.memoizedProps, n);
            (n.ref === null || n.ref.name !== i) && (n.ref = lp(i)), a = n.ref;
            break;
          case 7:
            if (e.stateNode === null) {
              var d = new Kt(e);
              p(
                e.child,
                !1,
                Oy,
                d,
                void 0,
                void 0
              ), e.stateNode = d;
            }
            a = e.stateNode;
            break;
          default:
            a = e.stateNode;
        }
        typeof l == "function" ? e.refCleanup = l(a) : l.current = a;
      }
    } catch (b) {
      Ve(e, t, b);
    }
  }
  function wt(e, t) {
    var l = e.ref, a = e.refCleanup;
    if (l !== null)
      if (typeof a == "function")
        try {
          a();
        } catch (n) {
          Ve(e, t, n);
        } finally {
          e.refCleanup = null, e = e.alternate, e != null && (e.refCleanup = null);
        }
      else if (typeof l == "function")
        try {
          l(null);
        } catch (n) {
          Ve(e, t, n);
        }
      else l.current = null;
  }
  function To(e, t) {
    if ((e.tag === 5 || e.tag === 27 || e.tag === 6) && e.alternate === null && t !== null)
      for (var l = 0; l < t.length; l++)
        sp(
          e.stateNode,
          t[l]
        );
  }
  function Fh(e) {
    for (var t = e.return; t !== null && (cu(t) && sp(e.stateNode, t.stateNode), !su(t)); )
      t = t.return;
  }
  function qi(e) {
    for (var t = e.return; t !== null && (cu(t) && Dy(e.stateNode, t.stateNode), !su(t)); )
      t = t.return;
  }
  function su(e) {
    return e.tag === 5 || e.tag === 3 || e.tag === 27;
  }
  function cu(e) {
    return e && e.tag === 7 && e.stateNode !== null;
  }
  function uu(e) {
    var t = e.type, l = e.memoizedProps, a = e.stateNode;
    try {
      e: switch (t) {
        case "button":
        case "input":
        case "select":
        case "textarea":
          l.autoFocus && a.focus();
          break e;
        case "img":
          l.src ? a.src = l.src : l.srcSet && (a.srcset = l.srcSet);
      }
    } catch (n) {
      Ve(e, e.return, n);
    }
  }
  function du(e, t, l) {
    try {
      var a = e.stateNode;
      py(a, e.type, l, t), a[Rt] = t;
    } catch (n) {
      Ve(e, e.return, n);
    }
  }
  function Wh(e) {
    return e.tag === 5 || e.tag === 3 || e.tag === 26 || e.tag === 27 && ma(e.type) || e.tag === 4;
  }
  function fu(e) {
    e: for (; ; ) {
      for (; e.sibling === null; ) {
        if (e.return === null || Wh(e.return)) return null;
        e = e.return;
      }
      for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
        if (e.tag === 27 && ma(e.type) || e.flags & 2 || e.child === null || e.tag === 4) continue e;
        e.child.return = e, e = e.child;
      }
      if (!(e.flags & 2)) return e.stateNode;
    }
  }
  function gu(e, t, l, a) {
    var n = e.tag;
    if (n === 5 || n === 6)
      n = e.stateNode, t ? (l.nodeType === 9 ? l.body : l.nodeName === "HTML" ? l.ownerDocument.body : l).insertBefore(n, t) : (t = l.nodeType === 9 ? l.body : l.nodeName === "HTML" ? l.ownerDocument.body : l, t.appendChild(n), l = l._reactRootContainer, l != null || t.onclick !== null || (t.onclick = ml)), To(e, a), qe = !0;
    else if (n !== 4 && (n === 27 && (To(e, a), a = null, ma(e.type) && (l = e.stateNode, t = null)), e = e.child, e !== null))
      for (gu(
        e,
        t,
        l,
        a
      ), e = e.sibling; e !== null; )
        gu(
          e,
          t,
          l,
          a
        ), e = e.sibling;
  }
  function _o(e, t, l, a) {
    var n = e.tag;
    if (n === 5 || n === 6)
      n = e.stateNode, t ? l.insertBefore(n, t) : l.appendChild(n), To(e, a), qe = !0;
    else if (n !== 4 && (n === 27 && (To(e, a), a = null, ma(e.type) && (l = e.stateNode)), e = e.child, e !== null))
      for (_o(
        e,
        t,
        l,
        a
      ), e = e.sibling; e !== null; )
        _o(
          e,
          t,
          l,
          a
        ), e = e.sibling;
  }
  function Ih(e) {
    var t = e.stateNode, l = e.memoizedProps;
    try {
      for (var a = e.type, n = t.attributes; n.length; )
        t.removeAttributeNode(n[0]);
      St(t, a, l), t[vt] = e, t[Rt] = l;
    } catch (i) {
      Ve(e, e.return, i);
    }
  }
  var Mo = !1, Vt = null;
  function Ph(e) {
    (e.tag === 30 || (e.subtreeFlags & 33554432) !== 0) && (Mo = !0);
  }
  var xl = null;
  function e0() {
    var e = xl;
    return xl = null, e;
  }
  var jt = 0;
  function Cn(e, t, l, a, n) {
    return jt = 0, t0(
      e.child,
      t,
      l,
      a,
      n
    );
  }
  function t0(e, t, l, a, n) {
    for (var i = !1; e !== null; ) {
      if (e.tag === 5) {
        var d = e.stateNode;
        if (a !== null) {
          var b = Fu(d);
          a.push(b), b.view && (i = !0);
        } else
          i || Fu(d).view && (i = !0);
        Mo = !0, ep(
          d,
          jt === 0 ? t : t + "_" + jt,
          l
        ), jt++;
      } else (e.tag !== 22 || e.memoizedState === null) && (e.tag === 30 && n || t0(
        e.child,
        t,
        l,
        a,
        n
      ) && (i = !0));
      e = e.sibling;
    }
    return i;
  }
  function wl(e, t) {
    for (; e !== null; )
      e.tag === 5 ? tp(e.stateNode, e.memoizedProps) : (e.tag !== 22 || e.memoizedState === null) && (e.tag === 30 && t || wl(
        e.child,
        t
      )), e = e.sibling;
  }
  function zo(e) {
    if ((e.subtreeFlags & 18874368) !== 0)
      for (e = e.child; e !== null; ) {
        if ((e.tag !== 22 || e.memoizedState === null) && (zo(e), e.tag === 30 && (e.flags & 18874368) !== 0 && e.stateNode.paired)) {
          var t = e.memoizedProps;
          if (t.name == null || t.name === "auto")
            throw Error(c(544));
          var l = t.name;
          t = Hl(t.default, t.share), t !== "none" && (Cn(
            e,
            l,
            t,
            null,
            !1
          ) || wl(e.child, !1));
        }
        e = e.sibling;
      }
  }
  function hu(e, t) {
    if (e.tag === 30) {
      var l = e.stateNode, a = e.memoizedProps, n = Ul(a, l), i = Hl(
        a.default,
        l.paired ? a.share : a.enter
      );
      i !== "none" ? Cn(e, n, i, null, !1) ? (zo(e), l.paired || t || kn(e, a.onEnter)) : wl(e.child, !1) : zo(e);
    } else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        hu(e, t), e = e.sibling;
    else zo(e);
  }
  function pu(e) {
    if (Vt !== null && Vt.size !== 0) {
      var t = Vt;
      if ((e.subtreeFlags & 18874368) !== 0)
        for (e = e.child; e !== null; ) {
          if (e.tag !== 22 || e.memoizedState === null) {
            if (e.tag === 30 && (e.flags & 18874368) !== 0) {
              var l = e.memoizedProps, a = l.name;
              if (a != null && a !== "auto") {
                var n = t.get(a);
                if (n !== void 0) {
                  var i = Hl(
                    l.default,
                    l.share
                  );
                  if (i !== "none" && (Cn(
                    e,
                    a,
                    i,
                    null,
                    !1
                  ) ? (i = e.stateNode, n.paired = i, i.paired = n, kn(e, l.onShare)) : wl(e.child, !1)), t.delete(a), t.size === 0) break;
                }
              }
            }
            pu(e);
          }
          e = e.sibling;
        }
    }
  }
  function mu(e) {
    if (e.tag === 30) {
      var t = e.memoizedProps, l = Ul(t, e.stateNode), a = Vt !== null ? Vt.get(l) : void 0, n = Hl(
        t.default,
        a !== void 0 ? t.share : t.exit
      );
      n !== "none" && (Cn(e, l, n, null, !1) ? a !== void 0 ? (n = e.stateNode, a.paired = n, n.paired = a, Vt.delete(l), kn(e, t.onShare)) : kn(e, t.onExit) : wl(e.child, !1)), Vt !== null && pu(e);
    } else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        mu(e), e = e.sibling;
    else
      Vt !== null && pu(e);
  }
  function l0(e) {
    for (e = e.child; e !== null; ) {
      if (e.tag === 30) {
        var t = e.memoizedProps, l = Ul(t, e.stateNode);
        t = Hl(t.default, t.update), e.flags &= -5, t !== "none" && Cn(
          e,
          l,
          t,
          e.memoizedState = [],
          !1
        );
      } else
        (e.subtreeFlags & 33554432) !== 0 && l0(e);
      e = e.sibling;
    }
  }
  function vu(e) {
    if ((e.subtreeFlags & 18874368) !== 0)
      for (e = e.child; e !== null; ) {
        if (e.tag !== 22 || e.memoizedState === null) {
          if (e.tag === 30 && (e.flags & 18874368) !== 0) {
            var t = e.stateNode;
            t.paired !== null && (t.paired = null, wl(e.child, !1));
          }
          vu(e);
        }
        e = e.sibling;
      }
  }
  function No(e) {
    if (e.tag === 30)
      e.stateNode.paired = null, wl(e.child, !1), vu(e);
    else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        No(e), e = e.sibling;
    else vu(e);
  }
  function a0(e) {
    for (e = e.child; e !== null; )
      e.tag === 30 ? wl(e.child, !1) : (e.subtreeFlags & 33554432) !== 0 && a0(e), e = e.sibling;
  }
  function bu(e, t, l, a, n, i, d) {
    for (var b = !1; t !== null; ) {
      if (t.tag === 5) {
        var M = t.stateNode;
        if (i !== null && jt < i.length) {
          var k = i[jt], Q = Fu(M);
          (k.view || Q.view) && (b = !0);
          var te;
          if (te = (e.flags & 4) === 0)
            if (Q.clip) te = !0;
            else {
              te = k.rect;
              var H = Q.rect;
              te = te.y !== H.y || te.x !== H.x || te.height !== H.height || te.width !== H.width;
            }
          te && (e.flags |= 4), Q.abs ? Q = !k.abs : (k = k.rect, Q = Q.rect, Q = k.height !== Q.height || k.width !== Q.width), Q && (e.flags |= 32);
        } else e.flags |= 32;
        (e.flags & 4) !== 0 && ep(
          M,
          jt === 0 ? l : l + "_" + jt,
          n
        ), b && (e.flags & 4) !== 0 || (xl === null && (xl = []), xl.push(
          M,
          jt === 0 ? a : a + "_" + jt,
          t.memoizedProps
        )), jt++;
      } else (t.tag !== 22 || t.memoizedState === null) && (t.tag === 30 && d ? e.flags |= t.flags & 32 : bu(
        e,
        t.child,
        l,
        a,
        n,
        i,
        d
      ) && (b = !0));
      t = t.sibling;
    }
    return b;
  }
  function n0(e, t) {
    for (e = e.child; e !== null; ) {
      if (e.tag === 30) {
        var l = e.memoizedProps, a = e.stateNode, n = Ul(l, a), i = Hl(l.default, l.update), d;
        d = e.memoizedState, e.memoizedState = null, a = e;
        var b = e.child;
        jt = 0, n = bu(
          a,
          b,
          n,
          n,
          i,
          d,
          !1
        ), (e.flags & 4) !== 0 && n && kn(e, l.onUpdate);
      } else
        (e.subtreeFlags & 33554432) !== 0 && n0(e);
      e = e.sibling;
    }
  }
  var ht = !1, Ye = !1, Sl = !1, yu = !1, i0 = typeof WeakSet == "function" ? WeakSet : Set, pt = null, El = !1, Gi = !1, Ao = !1, xu = !1;
  function Vb(e, t, l) {
    if (e = e.containerInfo, $u = Jn, e = cg(e), rc(e)) {
      if ("selectionStart" in e)
        var a = {
          start: e.selectionStart,
          end: e.selectionEnd
        };
      else
        e: {
          a = (a = e.ownerDocument) && a.defaultView || window;
          var n = a.getSelection && a.getSelection();
          if (n && n.rangeCount !== 0) {
            a = n.anchorNode;
            var i = n.anchorOffset, d = n.focusNode;
            n = n.focusOffset;
            try {
              a.nodeType, d.nodeType;
            } catch {
              a = null;
              break e;
            }
            var b = 0, M = -1, k = -1, Q = 0, te = 0, H = e, G = null;
            t: for (; ; ) {
              for (var fe; H !== a || i !== 0 && H.nodeType !== 3 || (M = b + i), H !== d || n !== 0 && H.nodeType !== 3 || (k = b + n), H.nodeType === 3 && (b += H.nodeValue.length), (fe = H.firstChild) !== null; )
                G = H, H = fe;
              for (; ; ) {
                if (H === e) break t;
                if (G === a && ++Q === i && (M = b), G === d && ++te === n && (k = b), (fe = H.nextSibling) !== null) break;
                H = G, G = H.parentNode;
              }
              H = fe;
            }
            a = M === -1 || k === -1 ? null : { start: M, end: k };
          } else a = null;
        }
      a = a || { start: 0, end: 0 };
    } else a = null;
    for (Qu = { focusedElem: e, selectionRange: a }, Jn = !1, l = (l & 335544064) === l, pt = t, t = l ? 9270 : 1024; pt !== null; ) {
      if (e = pt, l && (a = e.deletions, a !== null))
        for (i = 0; i < a.length; i++)
          l && mu(a[i]);
      if (e.alternate === null && (e.flags & 2) !== 0)
        l && Ph(e), Ro(l);
      else {
        if (e.tag === 22) {
          if (a = e.alternate, e.memoizedState !== null) {
            a !== null && a.memoizedState === null && l && mu(a), Ro(l);
            continue;
          } else if (a !== null && a.memoizedState !== null) {
            l && Ph(e), Ro(l);
            continue;
          }
        }
        a = e.child, (e.subtreeFlags & t) !== 0 && a !== null ? (a.return = e, pt = a) : (l && l0(e), Ro(l));
      }
    }
    Vt = null;
  }
  function Ro(e) {
    for (; pt !== null; ) {
      var t = pt, l = e, a = t.alternate, n = t.flags;
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if ((n & 1024) !== 0 && a !== null) {
            l = void 0, n = a.memoizedProps, a = a.memoizedState;
            var i = t.stateNode;
            try {
              var d = Qa(
                t.type,
                n
              );
              l = i.getSnapshotBeforeUpdate(
                d,
                a
              ), i.__reactInternalSnapshotBeforeUpdate = l;
            } catch (b) {
              Ve(t, t.return, b);
            }
          }
          break;
        case 3:
          if ((n & 1024) !== 0) {
            if (a = t.stateNode.containerInfo, l = a.nodeType, l === 9)
              Pu(a);
            else if (l === 1)
              switch (a.nodeName) {
                case "HEAD":
                case "HTML":
                case "BODY":
                  Pu(a);
                  break;
                default:
                  a.textContent = "";
              }
          }
          break;
        case 5:
        case 26:
        case 27:
        case 6:
        case 4:
        case 17:
          break;
        case 30:
          l && a !== null && (l = Ul(
            a.memoizedProps,
            a.stateNode
          ), n = t.memoizedProps, n = Hl(n.default, n.update), n !== "none" && Cn(
            a,
            l,
            n,
            a.memoizedState = [],
            !0
          ));
          break;
        default:
          if ((n & 1024) !== 0) throw Error(c(163));
      }
      if (a = t.sibling, a !== null) {
        a.return = t.return, pt = a;
        break;
      }
      pt = t.return;
    }
  }
  function r0(e, t, l) {
    var a = l.flags;
    switch (l.tag) {
      case 0:
      case 11:
      case 15:
        Tl(e, l), a & 4 && ki(5, l);
        break;
      case 1:
        if (Tl(e, l), a & 4)
          if (e = l.stateNode, t === null)
            try {
              e.componentDidMount();
            } catch (d) {
              Ve(l, l.return, d);
            }
          else {
            var n = Qa(
              l.type,
              t.memoizedProps
            );
            t = t.memoizedState;
            try {
              e.componentDidUpdate(
                n,
                t,
                e.__reactInternalSnapshotBeforeUpdate
              );
            } catch (d) {
              Ve(
                l,
                l.return,
                d
              );
            }
          }
        a & 64 && Kh(l), a & 512 && yl(l, l.return);
        break;
      case 3:
        if (Tl(e, l), a & 64 && (e = l.updateQueue, e !== null)) {
          if (t = null, l.child !== null)
            switch (l.child.tag) {
              case 27:
              case 5:
                t = l.child.stateNode;
                break;
              case 1:
                t = l.child.stateNode;
            }
          try {
            Lg(e, t);
          } catch (d) {
            Ve(l, l.return, d);
          }
        }
        break;
      case 27:
        t === null && a & 4 && Ih(l);
      case 26:
      case 5:
        Tl(e, l), t === null && a & 4 && uu(l), a & 512 && yl(l, l.return);
        break;
      case 12:
        Tl(e, l);
        break;
      case 31:
        Tl(e, l), a & 4 && u0(e, l);
        break;
      case 13:
        Tl(e, l), a & 4 && d0(e, l), a & 64 && (e = l.memoizedState, e !== null && (e = e.dehydrated, e !== null && (l = ly.bind(
          null,
          l
        ), Ly(e, l))));
        break;
      case 22:
        if (a = l.memoizedState !== null || ht, !a) {
          var i = t !== null && t.memoizedState !== null || Ye;
          t = ht, n = Ye, ht = a, (Ye = i) && !n ? (a = 2, (l.subtreeFlags & 8772) !== 0 && (a |= 1), ul(
            e,
            l,
            a
          )) : Tl(e, l), ht = t, Ye = n;
        }
        break;
      case 30:
        Tl(e, l), a & 512 && yl(l, l.return);
        break;
      case 7:
        a & 512 && yl(l, l.return);
      default:
        Tl(e, l);
    }
  }
  function wu(e, t) {
    for (e = e.child; e !== null; )
      o0(e, t), e = e.sibling;
  }
  function o0(e, t) {
    switch (e.tag) {
      case 5:
      case 26:
        try {
          var l = e.stateNode;
          if (t) {
            var a = l.style;
            typeof a.setProperty == "function" ? a.setProperty("display", "none", "important") : a.display = "none";
          } else {
            var n = e.stateNode, i = e.memoizedProps.style, d = i != null && i.hasOwnProperty("display") ? i.display : null;
            n.style.display = d == null || typeof d == "boolean" ? "" : ("" + d).trim();
          }
        } catch (M) {
          Ve(e, e.return, M);
        }
        Su(e, t);
        break;
      case 6:
        try {
          e.stateNode.nodeValue = t ? "" : e.memoizedProps, qe = !0;
        } catch (M) {
          Ve(e, e.return, M);
        }
        break;
      case 18:
        try {
          var b = e.stateNode;
          t ? P0(b, !0) : P0(e.stateNode, !1);
        } catch (M) {
          Ve(e, e.return, M);
        }
        break;
      case 22:
      case 23:
        e.memoizedState === null && wu(e, t);
        break;
      default:
        wu(e, t);
    }
  }
  function Su(e, t) {
    if (e.subtreeFlags & 67108864)
      for (e = e.child; e !== null; ) {
        e: {
          var l = e, a = t;
          switch (l.tag) {
            case 4:
              o0(l, a);
              break e;
            case 22:
              l.memoizedState === null && Su(l, a);
              break e;
            default:
              Su(l, a);
          }
        }
        e = e.sibling;
      }
  }
  function s0(e) {
    var t = e.alternate;
    t !== null && (e.alternate = null, s0(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && Dr(t)), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
  }
  var Ie = null, Ot = !1;
  function sl(e, t, l) {
    for (l = l.child; l !== null; )
      c0(e, t, l), l = l.sibling;
  }
  function c0(e, t, l) {
    if (kt && typeof kt.onCommitFiberUnmount == "function")
      try {
        kt.onCommitFiberUnmount(ui, l);
      } catch {
      }
    switch (l.tag) {
      case 26:
        Ye || wt(l, t), sl(
          e,
          t,
          l
        ), l.memoizedState ? l.memoizedState.count-- : l.stateNode && !Ye && (l = l.stateNode, l.parentNode.removeChild(l));
        break;
      case 27:
        Ye || wt(l, t), qi(l);
        var a = Ie, n = Ot;
        ma(l.type) && (Ie = l.stateNode, Ot = !1), sl(
          e,
          t,
          l
        ), gp(
          l.stateNode,
          l.type,
          l.memoizedProps
        ), Ie = a, Ot = n;
        break;
      case 5:
        Ye || wt(l, t), qi(l);
      case 6:
        if (l.tag === 6 && qi(l), a = Ie, n = Ot, Ie = null, sl(
          e,
          t,
          l
        ), Ie = a, Ot = n, Ie !== null)
          if (Ot)
            try {
              (Ie.nodeType === 9 ? Ie.body : Ie.nodeName === "HTML" ? Ie.ownerDocument.body : Ie).removeChild(l.stateNode), qe = !0;
            } catch (i) {
              Ve(
                l,
                t,
                i
              );
            }
          else
            try {
              Ie.removeChild(l.stateNode), qe = !0;
            } catch (i) {
              Ve(
                l,
                t,
                i
              );
            }
        break;
      case 18:
        Ie !== null && (Ot ? (e = Ie, I0(
          e.nodeType === 9 ? e.body : e.nodeName === "HTML" ? e.ownerDocument.body : e,
          l.stateNode
        ), Fn(e)) : I0(Ie, l.stateNode));
        break;
      case 4:
        a = Ie, n = Ot, Ie = l.stateNode.containerInfo, Ot = !0, sl(
          e,
          t,
          l
        ), Ie = a, Ot = n;
        break;
      case 0:
      case 11:
      case 14:
      case 15:
        ca(2, l, t), Ye || ca(4, l, t), sl(
          e,
          t,
          l
        );
        break;
      case 1:
        Ye || (wt(l, t), a = l.stateNode, typeof a.componentWillUnmount == "function" && Jh(
          l,
          t,
          a
        )), sl(
          e,
          t,
          l
        );
        break;
      case 21:
        sl(
          e,
          t,
          l
        );
        break;
      case 22:
        Ye = (a = Ye) || l.memoizedState !== null, sl(
          e,
          t,
          l
        ), Ye = a;
        break;
      case 30:
        wt(l, t), sl(
          e,
          t,
          l
        );
        break;
      case 7:
        Ye || wt(l, t), sl(
          e,
          t,
          l
        );
        break;
      default:
        sl(
          e,
          t,
          l
        );
    }
  }
  function u0(e, t) {
    if (t.memoizedState === null && (e = t.alternate, e !== null && (e = e.memoizedState, e !== null))) {
      e = e.dehydrated;
      try {
        Fn(e);
      } catch (l) {
        Ve(t, t.return, l);
      }
    }
  }
  function d0(e, t) {
    if (t.memoizedState === null && (e = t.alternate, e !== null && (e = e.memoizedState, e !== null && (e = e.dehydrated, e !== null))))
      try {
        Fn(e);
      } catch (l) {
        Ve(t, t.return, l);
      }
  }
  function $b(e) {
    switch (e.tag) {
      case 31:
      case 13:
      case 19:
        var t = e.stateNode;
        return t === null && (t = e.stateNode = new i0()), t;
      case 22:
        return e = e.stateNode, t = e._retryCache, t === null && (t = e._retryCache = new i0()), t;
      default:
        throw Error(c(435, e.tag));
    }
  }
  function Co(e, t) {
    var l = $b(e);
    t.forEach(function(a) {
      if (!l.has(a)) {
        l.add(a);
        var n = ay.bind(null, e, a);
        a.then(n, n);
      }
    });
  }
  function zt(e, t, l) {
    var a = t.deletions;
    if (a !== null)
      for (var n = 0; n < a.length; n++) {
        var i = a[n], d = e, b = t, M = b;
        e: for (; M !== null; ) {
          switch (M.tag) {
            case 27:
              if (ma(M.type)) {
                Ie = M.stateNode, Ot = !1;
                break e;
              }
              break;
            case 5:
              Ie = M.stateNode, Ot = !1;
              break e;
            case 3:
            case 4:
              Ie = M.stateNode.containerInfo, Ot = !0;
              break e;
          }
          M = M.return;
        }
        if (Ie === null) throw Error(c(160));
        c0(d, b, i), Ie = null, Ot = !1, d = i.alternate, d !== null && (d.return = null), i.return = null;
      }
    if (t.subtreeFlags & 13886)
      for (t = t.child; t !== null; )
        f0(t, e, l), t = t.sibling;
  }
  var cl = null;
  function f0(e, t, l) {
    var a = e.alternate, n = e.flags;
    switch (e.tag) {
      case 0:
      case 11:
      case 14:
      case 15:
        if (n & 4 && (a = e.updateQueue, a = a !== null ? a.events : null, a !== null))
          for (var i = 0; i < a.length; i++) {
            var d = a[i];
            d.ref.impl = d.nextImpl;
          }
        zt(t, e, l), Nt(e), n & 4 && (ca(3, e, e.return), ki(3, e), ca(5, e, e.return));
        break;
      case 1:
        zt(t, e, l), Nt(e), n & 512 && (Ye || a === null || wt(a, a.return)), n & 64 && ht && (e = e.updateQueue, e !== null && (t = e.callbacks, t !== null && (l = e.shared.hiddenCallbacks, e.shared.hiddenCallbacks = l === null ? t : l.concat(t))));
        break;
      case 26:
        if (i = cl, zt(t, e, l), Nt(e), n & 512 && (Ye || a === null || wt(a, a.return)), n & 4)
          if (n = a !== null ? a.memoizedState : null, l = e.memoizedState, a === null)
            if (l === null)
              if (e.stateNode === null)
                if (ht)
                  e.stateNode = J0(
                    e.type,
                    e.memoizedProps,
                    t.containerInfo,
                    e
                  );
                else {
                  e: {
                    t = e.type, l = e.memoizedProps, n = i.ownerDocument || i;
                    t: switch (t) {
                      case "title":
                        a = n.getElementsByTagName("title")[0], (!a || a[gi] || a[vt] || a.namespaceURI === "http://www.w3.org/2000/svg" || a.hasAttribute("itemprop")) && (a = n.createElement(t), n.head.insertBefore(
                          a,
                          n.querySelector("head > title")
                        )), St(a, t, l), a[vt] = e, ft(a), t = a;
                        break e;
                      case "link":
                        if (i = yp(
                          "link",
                          "href",
                          n
                        ).get(t + (l.href || ""))) {
                          for (d = 0; d < i.length; d++)
                            if (a = i[d], a.getAttribute("href") === (l.href == null || l.href === "" ? null : l.href) && a.getAttribute("rel") === (l.rel == null ? null : l.rel) && a.getAttribute("title") === (l.title == null ? null : l.title) && a.getAttribute("crossorigin") === (l.crossOrigin == null ? null : l.crossOrigin)) {
                              i.splice(d, 1);
                              break t;
                            }
                        }
                        a = n.createElement(t), St(a, t, l), n.head.appendChild(a);
                        break;
                      case "meta":
                        if (i = yp(
                          "meta",
                          "content",
                          n
                        ).get(t + (l.content || ""))) {
                          for (d = 0; d < i.length; d++)
                            if (a = i[d], a.getAttribute("content") === (l.content == null ? null : "" + l.content) && a.getAttribute("name") === (l.name == null ? null : l.name) && a.getAttribute("property") === (l.property == null ? null : l.property) && a.getAttribute("http-equiv") === (l.httpEquiv == null ? null : l.httpEquiv) && a.getAttribute("charset") === (l.charSet == null ? null : l.charSet)) {
                              i.splice(d, 1);
                              break t;
                            }
                        }
                        a = n.createElement(t), St(a, t, l), n.head.appendChild(a);
                        break;
                      default:
                        throw Error(c(468, t));
                    }
                    a[vt] = e, ft(a), t = a;
                  }
                  e.stateNode = t;
                }
              else
                ht || rd(i, e.type, e.stateNode);
            else
              e.stateNode = bp(
                i,
                l,
                e.memoizedProps
              );
          else
            n !== l ? (n === null ? (t = a.stateNode, t === null || Ye || t.parentNode.removeChild(t)) : n.count--, l === null ? ht || rd(i, e.type, e.stateNode) : bp(i, l, e.memoizedProps)) : l === null && e.stateNode !== null && du(
              e,
              e.memoizedProps,
              a.memoizedProps
            );
        break;
      case 27:
        zt(t, e, l), Nt(e), n & 512 && (Ye || a === null || wt(a, a.return)), a !== null && n & 4 && du(
          e,
          e.memoizedProps,
          a.memoizedProps
        );
        break;
      case 5:
        if (i = Sl, Sl = !1, zt(t, e, l), Sl = i, Nt(e), n & 512 && (Ye || a === null || wt(a, a.return)), e.flags & 32) {
          t = e.stateNode;
          try {
            gn(t, ""), qe = !0;
          } catch (Q) {
            Ve(e, e.return, Q);
          }
        }
        n & 4 && e.stateNode != null && (t = e.memoizedProps, du(
          e,
          t,
          a !== null ? a.memoizedProps : t
        )), n & 1024 && (yu = !0);
        break;
      case 6:
        if (zt(t, e, l), Nt(e), n & 4) {
          if (e.stateNode === null)
            throw Error(c(162));
          t = e.memoizedProps, l = e.stateNode;
          try {
            l.nodeValue = t, qe = !0;
          } catch (Q) {
            Ve(e, e.return, Q);
          }
        }
        break;
      case 3:
        if (qe = !1, Qo = null, i = cl, cl = Fi(t.containerInfo), zt(t, e, l), cl = i, Nt(e), n & 4 && a !== null && a.memoizedState.isDehydrated)
          try {
            Fn(t.containerInfo);
          } catch (Q) {
            Ve(e, e.return, Q);
          }
        yu && (yu = !1, g0(e)), qe = !1;
        break;
      case 4:
        n = Sl, Sl = ht, a = Of(), i = cl, cl = Fi(
          e.stateNode.containerInfo
        ), zt(t, e, l), Nt(e), cl = i, qe && Gi && (Ao = !0), qe = a, Sl = n;
        break;
      case 12:
        zt(t, e, l), Nt(e);
        break;
      case 31:
        zt(t, e, l), Nt(e), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 13:
        zt(t, e, l), Nt(e), e.child.flags & 8192 && e.memoizedState !== null != (a !== null && a.memoizedState !== null) && (Do = Bt()), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 22:
        i = e.memoizedState !== null, d = a !== null && a.memoizedState !== null;
        var b = ht, M = Ye, k = Sl;
        ht = b || i, Sl = k || i, Ye = M || d, zt(t, e, l), Ye = M, Sl = k, ht = b, Nt(e), n & 8192 && (t = e.stateNode, t._visibility = i ? t._visibility & -2 : t._visibility | 1, !i || a === null || d || ht || Ye || (t = d || Ye, l = ht, a = Ye, ht = i || ht, Ye = t, ua(e, 2), ht = l, Ye = a), !i && Sl || wu(e, i)), n & 4 && (t = e.updateQueue, t !== null && (l = t.retryQueue, l !== null && (t.retryQueue = null, Co(e, l))));
        break;
      case 19:
        zt(t, e, l), Nt(e), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 30:
        n & 512 && (Ye || a === null || wt(a, a.return)), n = Of(), i = Gi, d = (l & 335544064) === l, b = e.memoizedProps, Gi = d && Hl(
          b.default,
          b.update
        ) !== "none", zt(t, e, l), Nt(e), d && a !== null && qe && (e.flags |= 4), Gi = i, qe = n;
        break;
      case 21:
        break;
      case 7:
        n & 512 && (Ye || a === null || wt(a, a.return)), a && a.stateNode !== null && (a.stateNode._fragmentFiber = e);
      default:
        zt(t, e, l), Nt(e);
    }
  }
  function Nt(e) {
    var t = e.flags;
    if (t & 2) {
      try {
        for (var l, a = e.return; a !== null; ) {
          if (Wh(a)) {
            l = a;
            break;
          }
          a = a.return;
        }
        a = null;
        for (var n = e.return; n !== null; ) {
          if (cu(n)) {
            var i = n.stateNode;
            a === null ? a = [i] : a.push(i);
          }
          if (su(n)) break;
          n = n.return;
        }
        var d = a;
        if (l == null) throw Error(c(160));
        switch (l.tag) {
          case 27:
            var b = l.stateNode, M = fu(e);
            _o(
              e,
              M,
              b,
              d
            );
            break;
          case 5:
            var k = l.stateNode;
            l.flags & 32 && (gn(k, ""), l.flags &= -33);
            var Q = fu(e);
            _o(
              e,
              Q,
              k,
              d
            );
            break;
          case 3:
          case 4:
            var te = l.stateNode.containerInfo, H = fu(e);
            gu(
              e,
              H,
              te,
              d
            );
            break;
          default:
            throw Error(c(161));
        }
      } catch (G) {
        Ve(e, e.return, G);
      }
      e.flags &= -3;
    }
    t & 4096 && (e.flags &= -4097);
  }
  function g0(e) {
    if (e.subtreeFlags & 1024)
      for (e = e.child; e !== null; ) {
        var t = e;
        g0(t), t.tag === 5 && t.flags & 1024 && (t = t.stateNode, Jn = !0, t.reset(), Jn = !1), e = e.sibling;
      }
  }
  function jn(e, t) {
    if (t.subtreeFlags & 9270)
      for (t = t.child; t !== null; )
        h0(t, e), t = t.sibling;
    else n0(t);
  }
  function h0(e, t) {
    var l = e.alternate;
    if (l === null) hu(e, !1);
    else
      switch (e.tag) {
        case 3:
          if (xu = El = !1, e0(), jn(t, e), !El && !Ao) {
            if (e = xl, e !== null)
              for (var a = 0; a < e.length; a += 3) {
                l = e[a];
                var n = e[a + 1];
                tp(l, e[a + 2]), l = l.ownerDocument.documentElement, l !== null && l.animate(
                  { opacity: [0, 0], pointerEvents: ["none", "none"] },
                  {
                    duration: 0,
                    fill: "forwards",
                    pseudoElement: "::view-transition-group(" + n + ")"
                  }
                );
              }
            e = t.containerInfo, e = e.nodeType === 9 ? e.documentElement : e.ownerDocument.documentElement, e !== null && e.style.viewTransitionName === "" && (e.style.viewTransitionName = "none", e.animate(
              { opacity: [0, 0], pointerEvents: ["none", "none"] },
              {
                duration: 0,
                fill: "forwards",
                pseudoElement: "::view-transition-group(root)"
              }
            ), e.animate(
              { width: [0, 0], height: [0, 0] },
              {
                duration: 0,
                fill: "forwards",
                pseudoElement: "::view-transition"
              }
            )), xu = !0;
          }
          xl = null;
          break;
        case 5:
          jn(t, e);
          break;
        case 4:
          a = El, El = !1, jn(t, e), El && (Ao = !0), El = a;
          break;
        case 22:
          e.memoizedState === null && (l.memoizedState !== null ? hu(e, !1) : jn(t, e));
          break;
        case 30:
          a = El, n = e0(), El = !1, jn(t, e), El && (e.flags |= 4);
          var i = e.memoizedProps, d = e.stateNode;
          t = Ul(i, d), d = Ul(l.memoizedProps, d);
          var b = Hl(i.default, i.update);
          b === "none" ? t = !1 : (i = l.memoizedState, l.memoizedState = null, l = e.child, jt = 0, t = bu(
            e,
            l,
            t,
            d,
            b,
            i,
            !0
          ), jt !== (i === null ? 0 : i.length) && (e.flags |= 32)), (e.flags & 4) !== 0 && t ? (kn(
            e,
            e.memoizedProps.onUpdate
          ), xl = n) : n !== null && (n.push.apply(n, xl), xl = n), El = (e.flags & 32) !== 0 ? !0 : a;
          break;
        default:
          jn(t, e);
      }
  }
  function Tl(e, t) {
    if (t.subtreeFlags & 8772)
      for (t = t.child; t !== null; )
        r0(e, t.alternate, t), t = t.sibling;
  }
  function ua(e, t) {
    for (e = e.child; e !== null; ) {
      var l = e, a = t;
      switch (l.tag) {
        case 0:
        case 11:
        case 14:
        case 15:
          ca(4, l, l.return), ua(
            l,
            a
          );
          break;
        case 1:
          wt(l, l.return);
          var n = l.stateNode;
          typeof n.componentWillUnmount == "function" && Jh(
            l,
            l.return,
            n
          ), ua(
            l,
            a
          );
          break;
        case 27:
          (a & 2) !== 0 && gp(
            l.stateNode,
            l.type,
            l.memoizedProps
          );
        case 5:
          wt(l, l.return), l.tag !== 5 && l.tag !== 27 || qi(l), ua(
            l,
            a
          );
          break;
        case 6:
          qi(l);
          break;
        case 26:
          wt(l, l.return), n = l.stateNode, l.memoizedState !== null || n === null || Ye || n.parentNode.removeChild(n), ua(
            l,
            a
          );
          break;
        case 22:
          l.memoizedState === null && ua(
            l,
            a
          );
          break;
        case 30:
          wt(l, l.return), ua(
            l,
            a
          );
          break;
        case 7:
          wt(l, l.return);
        default:
          ua(
            l,
            a
          );
      }
      e = e.sibling;
    }
  }
  function ul(e, t, l) {
    for (l = (t.subtreeFlags & 8772) !== 0 ? l : l & -2, t = t.child; t !== null; ) {
      var a = t.alternate, n = e, i = t, d = i.flags, b = (l & 1) !== 0;
      switch (i.tag) {
        case 0:
        case 11:
        case 15:
          ul(
            n,
            i,
            l
          ), ki(4, i);
          break;
        case 1:
          if (ul(
            n,
            i,
            l
          ), a = i, n = a.stateNode, typeof n.componentDidMount == "function")
            try {
              n.componentDidMount();
            } catch (Q) {
              Ve(a, a.return, Q);
            }
          if (a = i, n = a.updateQueue, n !== null) {
            var M = a.stateNode;
            try {
              var k = n.shared.hiddenCallbacks;
              if (k !== null)
                for (n.shared.hiddenCallbacks = null, n = 0; n < k.length; n++)
                  Hg(k[n], M);
            } catch (Q) {
              Ve(a, a.return, Q);
            }
          }
          b && d & 64 && Kh(i), yl(i, i.return);
          break;
        case 27:
          (l & 2) !== 0 && Ih(i);
        case 5:
          i.tag !== 5 && i.tag !== 27 || Fh(i), ul(
            n,
            i,
            l
          ), b && a === null && d & 4 && uu(i), yl(i, i.return);
          break;
        case 6:
          Fh(i);
          break;
        case 26:
          M = i.stateNode, i.memoizedState !== null || M === null || ht || rd(
            Fi(M.ownerDocument),
            i.type,
            M
          ), ul(
            n,
            i,
            l
          ), b && a === null && d & 4 && uu(i), yl(i, i.return);
          break;
        case 12:
          ul(
            n,
            i,
            l
          );
          break;
        case 31:
          ul(
            n,
            i,
            l
          ), b && d & 4 && u0(n, i);
          break;
        case 13:
          ul(
            n,
            i,
            l
          ), b && d & 4 && d0(n, i);
          break;
        case 22:
          i.memoizedState === null && ul(
            n,
            i,
            l
          ), yl(i, i.return);
          break;
        case 30:
          ul(
            n,
            i,
            l
          ), yl(i, i.return);
          break;
        case 7:
          yl(i, i.return);
        default:
          ul(
            n,
            i,
            l
          );
      }
      t = t.sibling;
    }
  }
  function Eu(e, t) {
    var l = null;
    e !== null && e.memoizedState !== null && e.memoizedState.cachePool !== null && (l = e.memoizedState.cachePool.pool), e = null, t.memoizedState !== null && t.memoizedState.cachePool !== null && (e = t.memoizedState.cachePool.pool), e !== l && (e != null && e.refCount++, l != null && Mi(l));
  }
  function Tu(e, t) {
    e = null, t.alternate !== null && (e = t.alternate.memoizedState.cache), t = t.memoizedState.cache, t !== e && (t.refCount++, e != null && Mi(e));
  }
  function al(e, t, l, a) {
    var n = (l & 335544064) === l;
    if (t.subtreeFlags & (n ? 10262 : 10256))
      for (t = t.child; t !== null; )
        p0(
          e,
          t,
          l,
          a
        ), t = t.sibling;
    else n && a0(t);
  }
  function p0(e, t, l, a) {
    var n = (l & 335544064) === l;
    n && t.alternate === null && t.return !== null && t.return.alternate !== null && No(t);
    var i = t.flags;
    switch (t.tag) {
      case 0:
      case 11:
      case 15:
        al(
          e,
          t,
          l,
          a
        ), i & 2048 && ki(9, t);
        break;
      case 1:
        al(
          e,
          t,
          l,
          a
        );
        break;
      case 3:
        al(
          e,
          t,
          l,
          a
        ), n && xu && (e = e.containerInfo, e = e.nodeType === 9 ? e.body : e.nodeName === "HTML" ? e.ownerDocument.body : e, e.style.viewTransitionName === "root" && (e.style.viewTransitionName = ""), e = e.ownerDocument.documentElement, e !== null && e.style.viewTransitionName === "none" && (e.style.viewTransitionName = "")), i & 2048 && (i = null, t.alternate !== null && (i = t.alternate.memoizedState.cache), t = t.memoizedState.cache, t !== i && (t.refCount++, i != null && Mi(i)));
        break;
      case 12:
        if (i & 2048) {
          al(
            e,
            t,
            l,
            a
          ), i = t.stateNode;
          try {
            var d = t.memoizedProps, b = d.id, M = d.onPostCommit;
            typeof M == "function" && M(
              b,
              t.alternate === null ? "mount" : "update",
              i.passiveEffectDuration,
              -0
            );
          } catch (k) {
            Ve(t, t.return, k);
          }
        } else
          al(
            e,
            t,
            l,
            a
          );
        break;
      case 31:
        al(
          e,
          t,
          l,
          a
        );
        break;
      case 13:
        al(
          e,
          t,
          l,
          a
        );
        break;
      case 23:
        break;
      case 22:
        d = t.stateNode, b = t.alternate, t.memoizedState !== null ? (n && b !== null && b.memoizedState === null && No(b), d._visibility & 2 ? al(
          e,
          t,
          l,
          a
        ) : Yi(
          e,
          t
        )) : (n && b !== null && b.memoizedState !== null && No(t), d._visibility & 2 ? al(
          e,
          t,
          l,
          a
        ) : (d._visibility |= 2, On(
          e,
          t,
          l,
          a,
          (t.subtreeFlags & 10256) !== 0 || !1
        ))), i & 2048 && Eu(b, t);
        break;
      case 24:
        al(
          e,
          t,
          l,
          a
        ), i & 2048 && Tu(t.alternate, t);
        break;
      case 30:
        n && (i = t.alternate, i !== null && (wl(i.child, !0), wl(t.child, !0))), al(
          e,
          t,
          l,
          a
        );
        break;
      default:
        al(
          e,
          t,
          l,
          a
        );
    }
  }
  function On(e, t, l, a, n) {
    for (n = n && ((t.subtreeFlags & 10256) !== 0 || !1), t = t.child; t !== null; ) {
      var i = e, d = t, b = l, M = a, k = d.flags;
      switch (d.tag) {
        case 0:
        case 11:
        case 15:
          On(
            i,
            d,
            b,
            M,
            n
          ), ki(8, d);
          break;
        case 23:
          break;
        case 22:
          var Q = d.stateNode;
          d.memoizedState !== null ? Q._visibility & 2 ? On(
            i,
            d,
            b,
            M,
            n
          ) : Yi(
            i,
            d
          ) : (Q._visibility |= 2, On(
            i,
            d,
            b,
            M,
            n
          )), n && k & 2048 && Eu(
            d.alternate,
            d
          );
          break;
        case 24:
          On(
            i,
            d,
            b,
            M,
            n
          ), n && k & 2048 && Tu(d.alternate, d);
          break;
        default:
          On(
            i,
            d,
            b,
            M,
            n
          );
      }
      t = t.sibling;
    }
  }
  function Yi(e, t) {
    if (t.subtreeFlags & 10256)
      for (t = t.child; t !== null; ) {
        var l = e, a = t, n = a.flags;
        switch (a.tag) {
          case 22:
            Yi(l, a), n & 2048 && Eu(
              a.alternate,
              a
            );
            break;
          case 24:
            Yi(l, a), n & 2048 && Tu(a.alternate, a);
            break;
          default:
            Yi(l, a);
        }
        t = t.sibling;
      }
  }
  var Za = 8192;
  function Ka(e, t, l) {
    if (e.subtreeFlags & Za)
      for (e = e.child; e !== null; )
        m0(
          e,
          t,
          l
        ), e = e.sibling;
  }
  function m0(e, t, l) {
    switch (e.tag) {
      case 26:
        Ka(
          e,
          t,
          l
        ), e.flags & Za && (e.memoizedState !== null ? Wy(
          l,
          cl,
          e.memoizedState,
          e.memoizedProps
        ) : (e = e.stateNode, (t & 335544128) === t && Ep(l, e)));
        break;
      case 5:
        Ka(
          e,
          t,
          l
        ), e.flags & Za && (e = e.stateNode, (t & 335544128) === t && Ep(l, e));
        break;
      case 3:
      case 4:
        var a = cl;
        cl = Fi(e.stateNode.containerInfo), Ka(
          e,
          t,
          l
        ), cl = a;
        break;
      case 22:
        e.memoizedState === null && (a = e.alternate, a !== null && a.memoizedState !== null ? (a = Za, Za = 16777216, Ka(
          e,
          t,
          l
        ), Za = a) : Ka(
          e,
          t,
          l
        ));
        break;
      case 30:
        if ((e.flags & Za) !== 0 && (a = e.memoizedProps.name, a != null && a !== "auto")) {
          var n = e.stateNode;
          n.paired = null, Vt === null && (Vt = /* @__PURE__ */ new Map()), Vt.set(a, n);
        }
        Ka(
          e,
          t,
          l
        );
        break;
      default:
        Ka(
          e,
          t,
          l
        );
    }
  }
  function v0(e) {
    var t = e.alternate;
    if (t !== null && (e = t.child, e !== null)) {
      t.child = null;
      do
        t = e.sibling, e.sibling = null, e = t;
      while (e !== null);
    }
  }
  function Xi(e) {
    var t = e.deletions;
    if ((e.flags & 16) !== 0) {
      if (t !== null)
        for (var l = 0; l < t.length; l++) {
          var a = t[l];
          pt = a, y0(
            a,
            e
          );
        }
      v0(e);
    }
    if (e.subtreeFlags & 10256)
      for (e = e.child; e !== null; )
        b0(e), e = e.sibling;
  }
  function b0(e) {
    switch (e.tag) {
      case 0:
      case 11:
      case 15:
        Xi(e), e.flags & 2048 && ca(9, e, e.return);
        break;
      case 3:
        Xi(e);
        break;
      case 12:
        Xi(e);
        break;
      case 22:
        var t = e.stateNode;
        e.memoizedState !== null && t._visibility & 2 && (e.return === null || e.return.tag !== 13) ? (t._visibility &= -3, jo(e)) : Xi(e);
        break;
      default:
        Xi(e);
    }
  }
  function jo(e) {
    var t = e.deletions;
    if ((e.flags & 16) !== 0) {
      if (t !== null)
        for (var l = 0; l < t.length; l++) {
          var a = t[l];
          pt = a, y0(
            a,
            e
          );
        }
      v0(e);
    }
    for (e = e.child; e !== null; ) {
      switch (t = e, t.tag) {
        case 0:
        case 11:
        case 15:
          ca(8, t, t.return), jo(t);
          break;
        case 22:
          l = t.stateNode, l._visibility & 2 && (l._visibility &= -3, jo(t));
          break;
        default:
          jo(t);
      }
      e = e.sibling;
    }
  }
  function y0(e, t) {
    for (; pt !== null; ) {
      var l = pt;
      switch (l.tag) {
        case 0:
        case 11:
        case 15:
          ca(8, l, t);
          break;
        case 23:
        case 22:
          if (l.memoizedState !== null && l.memoizedState.cachePool !== null) {
            var a = l.memoizedState.cachePool.pool;
            a != null && a.refCount++;
          }
          break;
        case 24:
          Mi(l.memoizedState.cache);
      }
      if (a = l.child, a !== null) a.return = l, pt = a;
      else
        e: for (l = e; pt !== null; ) {
          a = pt;
          var n = a.sibling, i = a.return;
          if (s0(a), a === l) {
            pt = null;
            break e;
          }
          if (n !== null) {
            n.return = i, pt = n;
            break e;
          }
          pt = i;
        }
    }
  }
  var Qb = {
    getCacheForType: function(e) {
      var t = bt(ot), l = t.data.get(e);
      return l === void 0 && (l = e(), t.data.set(e, l)), l;
    },
    cacheSignal: function() {
      return bt(ot).controller.signal;
    }
  }, Zb = typeof WeakMap == "function" ? WeakMap : Map, Ge = 0, Je = null, De = null, Le = 0, Xe = 0, $t = null, da = !1, Dn = !1, _u = !1, $l = 0, tt = 0, fa = 0, Ja = 0, Oo = 0, Qt = 0, Un = 0, Vi = null, Dt = null, Mu = !1, Do = 0, x0 = 0, Uo = 1 / 0, Ho = null, ga = null, Pe = 0, dl = null, Fa = null, _l = 0, zu = 0, Nu = null, w0 = null, Hn = null, Ln = null, Bn = null, $i = 0, Lo = null;
  function Zt() {
    return (Ge & 2) !== 0 && Le !== 0 ? Le & -Le : W.T !== null ? Bu() : Tf();
  }
  function S0() {
    if (Qt === 0)
      if ((Le & 536870912) === 0 || Oe) {
        var e = Rr;
        Rr <<= 1, (Rr & 3932160) === 0 && (Rr = 262144), Qt = e;
      } else Qt = 536870912;
    return e = yt.current, e !== null && (e.flags |= 32), Qt;
  }
  function kn(e, t) {
    if (t != null) {
      var l = e.stateNode, a = l.ref;
      a === null && (a = l.ref = lp(
        Ul(e.memoizedProps, l)
      )), Ln === null && (Ln = []), Ln.push(t.bind(null, a));
    }
  }
  function Ut(e, t, l) {
    (e === Je && (Xe === 2 || Xe === 9) || e.cancelPendingCommit !== null) && (qn(e, 0), ha(
      e,
      Le,
      Qt,
      !1
    )), fi(e, l), ((Ge & 2) === 0 || e !== Je) && (e === Je && ((Ge & 2) === 0 && (Ja |= l), tt === 4 && ha(
      e,
      Le,
      Qt,
      !1
    )), Ml(e));
  }
  function E0(e, t, l) {
    if ((Ge & 6) !== 0) throw Error(c(327));
    var a = !l && (t & 127) === 0 && (t & e.expiredLanes) === 0 || di(e, t), n = a ? Fb(e, t) : Ru(e, t, !0), i = a;
    do {
      if (n === 0) {
        Dn && !a && ha(e, t, 0, !1);
        break;
      } else {
        if (l = e.current.alternate, i && !Kb(l)) {
          n = Ru(e, t, !1), i = !1;
          continue;
        }
        if (n === 2) {
          if (i = t, e.errorRecoveryDisabledLanes & i)
            var d = 0;
          else
            d = e.pendingLanes & -536870913, d = d !== 0 ? d : d & 536870912 ? 536870912 : 0;
          if (d !== 0) {
            t = d;
            e: {
              var b = e;
              n = Vi;
              var M = b.current.memoizedState.isDehydrated;
              if (M && (qn(b, d).flags |= 256), d = Ru(
                b,
                d,
                !1
              ), d !== 2 && d !== 6) {
                if (_u && !M) {
                  b.errorRecoveryDisabledLanes |= i, Ja |= i, n = 4;
                  break e;
                }
                i = Dt, Dt = n, i !== null && (Dt === null ? Dt = i : Dt.push.apply(
                  Dt,
                  i
                ));
              }
              n = d;
            }
            if (i = !1, n !== 2) continue;
          }
        }
        if (n === 1) {
          qn(e, 0), ha(e, t, 0, !0);
          break;
        }
        e: {
          switch (a = e, i = n, i) {
            case 0:
            case 1:
              throw Error(c(345));
            case 4:
              if ((t & 4194048) !== t && (t & 62914560) !== t)
                break;
            case 6:
              ha(
                a,
                t,
                Qt,
                !da
              );
              break e;
            case 2:
              Dt = null;
              break;
            case 3:
            case 5:
              break;
            default:
              throw Error(c(329));
          }
          if ((t & 62914560) === t && (n = Do + 300 - Bt(), 10 < n)) {
            if (ha(
              a,
              t,
              Qt,
              !da
            ), jr(a, 0, !0) !== 0) break e;
            _l = t, a.timeoutHandle = Ju(
              T0.bind(
                null,
                a,
                l,
                Dt,
                Ho,
                Mu,
                t,
                Qt,
                Ja,
                Un,
                da,
                i,
                "Throttled",
                -0,
                0
              ),
              n
            );
            break e;
          }
          T0(
            a,
            l,
            Dt,
            Ho,
            Mu,
            t,
            Qt,
            Ja,
            Un,
            da,
            i,
            null,
            -0,
            0
          );
        }
      }
      break;
    } while (!0);
    Ml(e);
  }
  function T0(e, t, l, a, n, i, d, b, M, k, Q, te, H, G) {
    e.timeoutHandle = -1;
    var fe = t.subtreeFlags, ve = (i & 335544064) === i;
    if (te = null, (ve || fe & 8192 || (fe & 16785408) === 16785408) && (te = {
      stylesheets: null,
      count: 0,
      imgCount: 0,
      imgBytes: 0,
      suspenseyImages: [],
      waitingForImages: !0,
      waitingForViewTransition: !1,
      unsuspend: ml
    }, Vt = null, m0(
      t,
      i,
      te
    ), ve && (fe = te, ve = e.containerInfo, ve = (ve.nodeType === 9 ? ve : ve.ownerDocument).__reactViewTransition, ve != null && (fe.count++, fe.waitingForViewTransition = !0, fe = Pi.bind(fe), ve.finished.then(fe, fe))), fe = (i & 62914560) === i ? Do - Bt() : (i & 4194048) === i ? x0 - Bt() : 0, fe = Iy(
      te,
      fe
    ), fe !== null)) {
      _l = i, e.cancelPendingCommit = fe(
        j0.bind(
          null,
          e,
          t,
          i,
          l,
          a,
          n,
          d,
          b,
          M,
          k,
          Q,
          te,
          null,
          H,
          G
        )
      ), ha(e, i, d, !k);
      return;
    }
    j0(
      e,
      t,
      i,
      l,
      a,
      n,
      d,
      b,
      M,
      k,
      Q,
      te
    );
  }
  function Kb(e) {
    for (var t = e; ; ) {
      var l = t.tag;
      if ((l === 0 || l === 11 || l === 15) && t.flags & 16384 && (l = t.updateQueue, l !== null && (l = l.stores, l !== null)))
        for (var a = 0; a < l.length; a++) {
          var n = l[a], i = n.getSnapshot;
          n = n.value;
          try {
            if (!Yt(i(), n)) return !1;
          } catch {
            return !1;
          }
        }
      if (l = t.child, t.subtreeFlags & 16384 && l !== null)
        l.return = t, t = l;
      else {
        if (t === e) break;
        for (; t.sibling === null; ) {
          if (t.return === null || t.return === e) return !0;
          t = t.return;
        }
        t.sibling.return = t.return, t = t.sibling;
      }
    }
    return !0;
  }
  function ha(e, t, l, a) {
    t = yf(e, t), t &= ~Oo, t &= ~Ja, e.suspendedLanes |= t, e.pingedLanes &= ~t, a && (e.warmLanes |= t), a = e.expirationTimes;
    for (var n = t; 0 < n; ) {
      var i = 31 - qt(n), d = 1 << i;
      a[i] = -1, n &= ~d;
    }
    l !== 0 && wf(e, l, t);
  }
  function Bo() {
    return (Ge & 6) === 0 ? (Qi(0), !1) : !0;
  }
  function Au() {
    if (De !== null) {
      if (Xe === 0)
        var e = De.return;
      else
        e = De, kl = La = null, Lc(e), Mn = null, Ai = 0, e = De;
      for (; e !== null; )
        Zh(e.alternate, e), e = e.return;
      De = null;
    }
  }
  function qn(e, t) {
    var l = e.timeoutHandle;
    return l !== -1 && (e.timeoutHandle = -1, by(l)), l = e.cancelPendingCommit, l !== null && (e.cancelPendingCommit = null, l()), _l = 0, Au(), Je = e, De = l = Ll(e.current, null), Le = t, Xe = 0, $t = null, da = !1, Dn = di(e, t), _u = !1, Un = Qt = Oo = Ja = fa = tt = 0, Dt = Vi = null, Mu = !1, $l = yf(e, t), $r(), l;
  }
  function _0(e, t) {
    Ne = null, W.H = vo, t === _n || t === lo ? (t = jg(), Xe = 3) : t === Tc ? (t = jg(), Xe = 4) : Xe = t === Ic ? 8 : t !== null && typeof t == "object" && typeof t.then == "function" ? 6 : 1, $t = t, De === null && (tt = 1, bo(
      e,
      Pt(t, e.current)
    ));
  }
  function M0() {
    var e = yt.current;
    return e === null ? !0 : (Le & 4194048) === Le ? Tt === null : (Le & 62914560) === Le || (Le & 536870912) !== 0 ? e === Tt : !1;
  }
  function z0() {
    var e = W.H;
    return W.H = vo, e === null ? vo : e;
  }
  function N0() {
    var e = W.A;
    return W.A = Qb, e;
  }
  function ko() {
    tt = 4, da || (Le & 4194048) !== Le && yt.current !== null || (Dn = !0), (fa & 134217727) === 0 && (Ja & 134217727) === 0 || Je === null || ha(
      Je,
      Le,
      Qt,
      !1
    );
  }
  function Ru(e, t, l) {
    var a = Ge;
    Ge |= 2;
    var n = z0(), i = N0();
    (Je !== e || Le !== t) && (Ho = null, qn(e, t)), t = !1;
    var d = tt;
    e: do
      try {
        if (Xe !== 0 && De !== null) {
          var b = De, M = $t;
          switch (Xe) {
            case 8:
              Au(), d = 6;
              break e;
            case 3:
            case 2:
            case 9:
            case 6:
              yt.current === null && (t = !0);
              var k = Xe;
              if (Xe = 0, $t = null, Gn(e, b, M, k), l && Dn) {
                d = 0;
                break e;
              }
              break;
            default:
              k = Xe, Xe = 0, $t = null, Gn(e, b, M, k);
          }
        }
        Jb(), d = tt;
        break;
      } catch (Q) {
        _0(e, Q);
      }
    while (!0);
    return t && e.shellSuspendCounter++, kl = La = null, Ge = a, W.H = n, W.A = i, De === null && (Je = null, Le = 0, $r()), d;
  }
  function Jb() {
    for (; De !== null; ) A0(De);
  }
  function Fb(e, t) {
    var l = Ge;
    Ge |= 2;
    var a = z0(), n = N0();
    Je !== e || Le !== t ? (Ho = null, Uo = Bt() + 500, qn(e, t)) : Dn = di(
      e,
      t
    );
    e: do
      try {
        if (Xe !== 0 && De !== null) {
          t = De;
          var i = $t;
          t: switch (Xe) {
            case 1:
              Xe = 0, $t = null, Gn(e, t, i, 1);
              break;
            case 2:
            case 9:
              if (Rg(i)) {
                Xe = 0, $t = null, R0(t);
                break;
              }
              t = function() {
                Xe !== 2 && Xe !== 9 || Je !== e || (Xe = 7), Ml(e);
              }, i.then(t, t);
              break e;
            case 3:
              Xe = 7;
              break e;
            case 4:
              Xe = 5;
              break e;
            case 7:
              Rg(i) ? (Xe = 0, $t = null, R0(t)) : (Xe = 0, $t = null, Gn(e, t, i, 7));
              break;
            case 5:
              var d = null;
              switch (De.tag) {
                case 26:
                  d = De.memoizedState;
                case 5:
                case 27:
                  var b = De;
                  if (d ? wp(d) : b.stateNode.complete) {
                    Xe = 0, $t = null;
                    var M = b.sibling;
                    if (M !== null) De = M;
                    else {
                      var k = b.return;
                      k !== null ? (De = k, qo(k)) : De = null;
                    }
                    break t;
                  }
              }
              Xe = 0, $t = null, Gn(e, t, i, 5);
              break;
            case 6:
              Xe = 0, $t = null, Gn(e, t, i, 6);
              break;
            case 8:
              Au(), tt = 6;
              break e;
            default:
              throw Error(c(462));
          }
        }
        Wb();
        break;
      } catch (Q) {
        _0(e, Q);
      }
    while (!0);
    return kl = La = null, W.H = a, W.A = n, Ge = l, De !== null ? 0 : (Je = null, Le = 0, $r(), tt);
  }
  function Wb() {
    for (; De !== null && !hv(); )
      A0(De);
  }
  function A0(e) {
    var t = $h(e.alternate, e, $l);
    e.memoizedProps = e.pendingProps, t === null ? qo(e) : De = t;
  }
  function R0(e) {
    var t = e, l = t.alternate;
    switch (t.tag) {
      case 15:
      case 0:
        t = Bh(
          l,
          t,
          t.pendingProps,
          t.type,
          void 0,
          Le
        );
        break;
      case 11:
        t = Bh(
          l,
          t,
          t.pendingProps,
          t.type.render,
          t.ref,
          Le
        );
        break;
      case 5:
        Lc(t);
        var a = t;
        a === gt && (Oe ? (Wr(a), a.tag === 5 && a.stateNode != null && (Fe = a.stateNode)) : (Wr(a), Oe = !0));
      default:
        Zh(l, t), t = De = yg(t, $l), t = $h(l, t, $l);
    }
    e.memoizedProps = e.pendingProps, t === null ? qo(e) : De = t;
  }
  function Gn(e, t, l, a) {
    kl = La = null, Lc(t), Mn = null, Ai = 0;
    var n = t.return;
    try {
      if (Bb(
        e,
        n,
        t,
        l,
        Le
      )) {
        tt = 1, bo(
          e,
          Pt(l, e.current)
        ), De = null;
        return;
      }
    } catch (i) {
      if (n !== null) throw De = n, i;
      tt = 1, bo(
        e,
        Pt(l, e.current)
      ), De = null;
      return;
    }
    t.flags & 32768 ? (Oe || a === 1 ? e = !0 : Dn || (Le & 536870912) !== 0 ? e = !1 : (da = e = !0, (a === 2 || a === 9 || a === 3 || a === 6) && (a = yt.current, a !== null && a.tag === 13 && (a.flags |= 16384))), C0(t, e)) : qo(t);
  }
  function qo(e) {
    var t = e;
    do {
      if ((t.flags & 32768) !== 0) {
        C0(
          t,
          da
        );
        return;
      }
      e = t.return;
      var l = Yb(
        t.alternate,
        t,
        $l
      );
      if (l !== null) {
        De = l;
        return;
      }
      if (t = t.sibling, t !== null) {
        De = t;
        return;
      }
      De = t = e;
    } while (t !== null);
    tt === 0 && (tt = 5);
  }
  function C0(e, t) {
    do {
      var l = Xb(e.alternate, e);
      if (l !== null) {
        l.flags &= 32767, De = l;
        return;
      }
      if (l = e.return, l !== null && (l.flags |= 32768, l.subtreeFlags = 0, l.deletions = null), !t && (e = e.sibling, e !== null)) {
        De = e;
        return;
      }
      De = e = l;
    } while (e !== null);
    tt = 6, De = null;
  }
  function j0(e, t, l, a, n, i, d, b, M, k, Q, te) {
    e.cancelPendingCommit = null;
    do
      Go();
    while (Pe !== 0);
    if ((Ge & 6) !== 0) throw Error(c(327));
    if (t !== null) {
      if (t === e.current) throw Error(c(177));
      e === Je && (De = Je = null, Le = 0), Fa = t, dl = e, _l = l, Nu = n, w0 = a, Ib(
        e,
        t,
        l,
        d,
        b,
        M,
        te
      );
    }
  }
  function Ib(e, t, l, a, n, i, d) {
    var b = t.lanes | t.childLanes;
    if (zu = b, b |= dc, Tv(
      e,
      l,
      b,
      a,
      n,
      i
    ), Ln = null, (l & 335544064) === l ? (Bn = Mb(e), a = 10262) : (Bn = null, a = 10256), (t.subtreeFlags & a) !== 0 || (t.flags & a) !== 0 ? (e.callbackNode = null, e.callbackPriority = 0, ny(Nr, function() {
      return Du(), null;
    })) : (e.callbackNode = null, e.callbackPriority = 0), Mo = !1, a = (t.flags & 13878) !== 0, (t.subtreeFlags & 13878) !== 0 || a) {
      a = W.T, W.T = null, n = ce.p, ce.p = 2, i = Ge, Ge |= 4;
      try {
        Vb(e, t, l);
      } finally {
        Ge = i, ce.p = n, W.T = a;
      }
    }
    Pe = 1, Mo ? Hn = Ty(
      d,
      e.containerInfo,
      Bn,
      Cu,
      ju,
      ey,
      Ou,
      Du,
      Pb
    ) : (Cu(), ju(), Ou());
  }
  function Pb(e) {
    if (Pe !== 0) {
      var t = dl.onRecoverableError;
      t(e, { componentStack: null });
    }
  }
  function ey() {
    Pe === 3 && (Pe = 0, h0(Fa, dl), Pe = 4);
  }
  function Cu() {
    if (Pe === 1) {
      Pe = 0;
      var e = dl, t = Fa, l = _l, a = (t.flags & 13878) !== 0;
      if ((t.subtreeFlags & 13878) !== 0 || a) {
        a = W.T, W.T = null;
        var n = ce.p;
        ce.p = 2;
        var i = Ge;
        Ge |= 4;
        try {
          Gi = Ao = !1, f0(t, e, l), l = Qu;
          var d = cg(e.containerInfo), b = l.focusedElem, M = l.selectionRange;
          if (d !== b && b && b.ownerDocument && sg(
            b.ownerDocument.documentElement,
            b
          )) {
            if (M !== null && rc(b)) {
              var k = M.start, Q = M.end;
              if (Q === void 0 && (Q = k), "selectionStart" in b)
                b.selectionStart = k, b.selectionEnd = Math.min(
                  Q,
                  b.value.length
                );
              else {
                var te = b.ownerDocument || document, H = te && te.defaultView || window;
                if (H.getSelection) {
                  var G = H.getSelection(), fe = b.textContent.length, ve = Math.min(M.start, fe), Ae = M.end === void 0 ? ve : Math.min(M.end, fe);
                  !G.extend && ve > Ae && (d = Ae, Ae = ve, ve = d);
                  var B = og(
                    b,
                    ve
                  ), D = og(
                    b,
                    Ae
                  );
                  if (B && D && (G.rangeCount !== 1 || G.anchorNode !== B.node || G.anchorOffset !== B.offset || G.focusNode !== D.node || G.focusOffset !== D.offset)) {
                    var q = te.createRange();
                    q.setStart(B.node, B.offset), G.removeAllRanges(), ve > Ae ? (G.addRange(q), G.extend(D.node, D.offset)) : (q.setEnd(D.node, D.offset), G.addRange(q));
                  }
                }
              }
            }
            for (te = [], G = b; G = G.parentNode; )
              G.nodeType === 1 && te.push({
                element: G,
                left: G.scrollLeft,
                top: G.scrollTop
              });
            for (typeof b.focus == "function" && b.focus(), b = 0; b < te.length; b++) {
              var ee = te[b];
              ee.element.scrollLeft = ee.left, ee.element.scrollTop = ee.top;
            }
          }
          Jn = !!$u, Qu = $u = null;
        } finally {
          Ge = i, ce.p = n, W.T = a;
        }
      }
      e.current = t, Pe = 2;
    }
  }
  function ju() {
    if (Pe === 2) {
      Pe = 0;
      var e = dl, t = Fa, l = (t.flags & 8772) !== 0;
      if ((t.subtreeFlags & 8772) !== 0 || l) {
        l = W.T, W.T = null;
        var a = ce.p;
        ce.p = 2;
        var n = Ge;
        Ge |= 4;
        try {
          r0(e, t.alternate, t);
        } finally {
          Ge = n, ce.p = a, W.T = l;
        }
      }
      Pe = 3;
    }
  }
  function Ou() {
    if (Pe === 4 || Pe === 3) {
      Pe = 0;
      var e = Hn;
      Hn = null, pv();
      var t = dl, l = Fa, a = _l, n = w0, i = (a & 335544064) === a ? 10262 : 10256;
      if ((l.subtreeFlags & i) !== 0 || (l.flags & i) !== 0 ? Pe = 5 : (Pe = 0, Fa = dl = null, O0(t, t.pendingLanes)), i = t.pendingLanes, i === 0 && (ga = null), Ys(a), l = l.stateNode, kt && typeof kt.onCommitFiberRoot == "function")
        try {
          kt.onCommitFiberRoot(
            ui,
            l,
            void 0,
            (l.current.flags & 128) === 128
          );
        } catch {
        }
      if (n !== null) {
        l = W.T, i = ce.p, ce.p = 2, W.T = null;
        try {
          for (var d = t.onRecoverableError, b = 0; b < n.length; b++) {
            var M = n[b];
            d(M.value, {
              componentStack: M.stack
            });
          }
        } finally {
          W.T = l, ce.p = i;
        }
      }
      if (n = Ln, d = Bn, Bn = null, n !== null && (Ln = null, d === null && (d = []), e !== null))
        for (M = 0; M < n.length; M++)
          l = (0, n[M])(
            d
          ), l !== void 0 && e.finished.finally(l);
      (_l & 3) !== 0 && Go(), Ml(t), i = t.pendingLanes, (a & 261930) !== 0 && (i & 42) !== 0 ? t === Lo ? $i++ : ($i = 0, Lo = t) : ($i = 0, Lo = null), Qi(0);
    }
  }
  function O0(e, t) {
    (e.pooledCacheLanes &= t) === 0 && (t = e.pooledCache, t != null && (e.pooledCache = null, Mi(t)));
  }
  function Go() {
    return Hn !== null && (Hn.skipTransition(), Hn = null), Cu(), ju(), Ou(), Du();
  }
  function Du() {
    if (Pe !== 5) return !1;
    var e = dl, t = zu;
    zu = 0;
    var l = Ys(_l), a = W.T, n = ce.p;
    try {
      ce.p = 32 > l ? 32 : l, W.T = null, l = Nu, Nu = null;
      var i = dl, d = _l;
      if (Pe = 0, Fa = dl = null, _l = 0, (Ge & 6) !== 0) throw Error(c(331));
      var b = Ge;
      if (Ge |= 4, b0(i.current), p0(
        i,
        i.current,
        d,
        l
      ), Ge = b, Qi(0, !1), kt && typeof kt.onPostCommitFiberRoot == "function")
        try {
          kt.onPostCommitFiberRoot(ui, i);
        } catch {
        }
      return !0;
    } finally {
      ce.p = n, W.T = a, O0(e, t);
    }
  }
  function D0(e, t, l) {
    t = Pt(l, t), t = Wc(e.stateNode, t, 2), e = ia(e, t, 2), e !== null && (fi(e, 2), Ml(e));
  }
  function Ve(e, t, l) {
    if (e.tag === 3)
      D0(e, e, l);
    else
      for (; t !== null; ) {
        if (t.tag === 3) {
          D0(
            t,
            e,
            l
          );
          break;
        } else if (t.tag === 1) {
          var a = t.stateNode;
          if (typeof t.type.getDerivedStateFromError == "function" || typeof a.componentDidCatch == "function" && (ga === null || !ga.has(a))) {
            e = Pt(l, e), l = Rh(2), a = ia(t, l, 2), a !== null && (Ch(
              l,
              a,
              t,
              e
            ), fi(a, 2), Ml(a));
            break;
          }
        }
        t = t.return;
      }
  }
  function Uu(e, t, l) {
    var a = e.pingCache;
    if (a === null) {
      a = e.pingCache = new Zb();
      var n = /* @__PURE__ */ new Set();
      a.set(t, n);
    } else
      n = a.get(t), n === void 0 && (n = /* @__PURE__ */ new Set(), a.set(t, n));
    n.has(l) || (_u = !0, n.add(l), e = ty.bind(null, e, t, l), t.then(e, e));
  }
  function ty(e, t, l) {
    var a = e.pingCache;
    a !== null && a.delete(t), e.pingedLanes |= e.suspendedLanes & l, e.warmLanes &= ~l, Je === e && (Le & l) === l && ((tt === 4 || tt === 3 && (Le & 62914560) === Le && 300 > Bt() - Do) && (Ge & 2) === 0 ? qn(e, 0) : Oo |= l, Un === Le && (Un = 0)), Ml(e);
  }
  function U0(e, t) {
    t === 0 && (t = xf()), e = Da(e, t), e !== null && (fi(e, t), Ml(e));
  }
  function ly(e) {
    var t = e.memoizedState, l = 0;
    t !== null && (l = t.retryLane), U0(e, l);
  }
  function ay(e, t) {
    var l = 0;
    switch (e.tag) {
      case 31:
      case 13:
        var a = e.stateNode, n = e.memoizedState;
        n !== null && (l = n.retryLane);
        break;
      case 19:
        a = e.stateNode;
        break;
      case 22:
        a = e.stateNode._retryCache;
        break;
      default:
        throw Error(c(314));
    }
    a !== null && a.delete(t), U0(e, l);
  }
  function ny(e, t) {
    return on(e, t);
  }
  var Yn = null, Xn = null, Hu = !1, Yo = !1, Lu = !1, pa = 0;
  function Ml(e) {
    e !== Xn && e.next === null && (Xn === null ? Yn = Xn = e : Xn = Xn.next = e), Yo = !0, Hu || (Hu = !0, ry());
  }
  function Qi(e, t) {
    if (!Lu && Yo) {
      Lu = !0;
      do
        for (var l = !1, a = Yn; a !== null; ) {
          if (e !== 0) {
            var n = a.pendingLanes;
            if (n === 0) var i = 0;
            else {
              var d = a.suspendedLanes, b = a.pingedLanes;
              i = (1 << 31 - qt(42 | e) + 1) - 1, i &= n & ~(d & ~b), i = i & 201326741 ? i & 201326741 | 1 : i ? i | 2 : 0;
            }
            i !== 0 && (l = !0, k0(a, i));
          } else
            i = Le, i = jr(
              a,
              a === Je ? i : 0,
              a.cancelPendingCommit !== null || a.timeoutHandle !== -1
            ), (i & 3) === 0 || di(a, i) || (l = !0, k0(a, i));
          a = a.next;
        }
      while (l);
      Lu = !1;
    }
  }
  function iy() {
    H0();
  }
  function H0() {
    Yo = Hu = !1;
    var e = 0;
    pa !== 0 && vy() && (e = pa);
    for (var t = Bt(), l = null, a = Yn; a !== null; ) {
      var n = a.next, i = L0(a, t);
      i === 0 ? (a.next = null, l === null ? Yn = n : l.next = n, n === null && (Xn = l)) : (l = a, (e !== 0 || (i & 3) !== 0) && (Yo = !0)), a = n;
    }
    Pe !== 0 && Pe !== 5 || Qi(e), pa !== 0 && (pa = 0);
  }
  function L0(e, t) {
    for (var l = e.suspendedLanes, a = e.pingedLanes, n = e.expirationTimes, i = e.pendingLanes & -62914561; 0 < i; ) {
      var d = 31 - qt(i), b = 1 << d, M = n[d];
      M === -1 ? ((b & l) === 0 || (b & a) !== 0) && (n[d] = Ev(b, t)) : M <= t && (e.expiredLanes |= b), i &= ~b;
    }
    if (t = Je, l = Le, l = jr(
      e,
      e === t ? l : 0,
      e.cancelPendingCommit !== null || e.timeoutHandle !== -1
    ), a = e.callbackNode, l === 0 || e === t && (Xe === 2 || Xe === 9) || e.cancelPendingCommit !== null)
      return a !== null && a !== null && ks(a), e.callbackNode = null, e.callbackPriority = 0;
    if ((l & 3) === 0 || di(e, l)) {
      if (t = l & -l, t === e.callbackPriority) return t;
      switch (a !== null && ks(a), Ys(l)) {
        case 2:
        case 8:
          l = vf;
          break;
        case 32:
          l = Nr;
          break;
        case 268435456:
          l = bf;
          break;
        default:
          l = Nr;
      }
      return a = B0.bind(null, e), l = on(l, a), e.callbackPriority = t, e.callbackNode = l, t;
    }
    return a !== null && a !== null && ks(a), e.callbackPriority = 2, e.callbackNode = null, 2;
  }
  function B0(e, t) {
    if (Pe !== 0 && Pe !== 5)
      return e.callbackNode = null, e.callbackPriority = 0, null;
    var l = e.callbackNode;
    if (Go() && e.callbackNode !== l)
      return null;
    var a = Le;
    return a = jr(
      e,
      e === Je ? a : 0,
      e.cancelPendingCommit !== null || e.timeoutHandle !== -1
    ), a === 0 ? null : (E0(e, a, t), L0(e, Bt()), e.callbackNode != null && e.callbackNode === l ? B0.bind(null, e) : null);
  }
  function k0(e, t) {
    if (Go()) return null;
    E0(e, t, !0);
  }
  function ry() {
    yy(function() {
      (Ge & 6) !== 0 ? on(
        mf,
        iy
      ) : H0();
    });
  }
  function Bu() {
    if (pa === 0) {
      var e = qa;
      e === 0 && (e = Ar, Ar <<= 1, (Ar & 261888) === 0 && (Ar = 256)), pa = e;
    }
    return pa;
  }
  function q0(e) {
    return e == null || typeof e == "symbol" || typeof e == "boolean" ? null : typeof e == "function" ? e : Lr(e);
  }
  function oy(e, t, l, a, n) {
    if (t === "submit" && l && l.stateNode === n) {
      var i = q0(
        (n[Rt] || null).action
      ), d = a.submitter;
      d && (t = (t = d[Rt] || null) ? q0(t.formAction) : d.getAttribute("formAction"), t !== null && (i = t, d = null));
      var b = new Gr(
        "action",
        "action",
        null,
        a,
        n
      );
      e.push({
        event: b,
        listeners: [
          {
            instance: null,
            listener: function() {
              if (a.defaultPrevented) {
                if (pa !== 0) {
                  var M = new FormData(n, d);
                  Qc(
                    l,
                    {
                      pending: !0,
                      data: M,
                      method: n.method,
                      action: i
                    },
                    null,
                    M
                  );
                }
              } else
                typeof i == "function" && (b.preventDefault(), M = new FormData(n, d), Qc(
                  l,
                  {
                    pending: !0,
                    data: M,
                    method: n.method,
                    action: i
                  },
                  i,
                  M
                ));
            },
            currentTarget: n
          }
        ]
      });
    }
  }
  for (var ku = 0; ku < uc.length; ku++) {
    var qu = uc[ku], sy = qu.toLowerCase(), cy = qu[0].toUpperCase() + qu.slice(1);
    ol(
      sy,
      "on" + cy
    );
  }
  ol(fg, "onAnimationEnd"), ol(gg, "onAnimationIteration"), ol(hg, "onAnimationStart"), ol("dblclick", "onDoubleClick"), ol("focusin", "onFocus"), ol("focusout", "onBlur"), ol(bb, "onTransitionRun"), ol(yb, "onTransitionStart"), ol(xb, "onTransitionCancel"), ol(pg, "onTransitionEnd"), dn("onMouseEnter", ["mouseout", "mouseover"]), dn("onMouseLeave", ["mouseout", "mouseover"]), dn("onPointerEnter", ["pointerout", "pointerover"]), dn("onPointerLeave", ["pointerout", "pointerover"]), Ca(
    "onChange",
    "change click focusin focusout input keydown keyup selectionchange".split(" ")
  ), Ca(
    "onSelect",
    "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(
      " "
    )
  ), Ca("onBeforeInput", [
    "compositionend",
    "keypress",
    "textInput",
    "paste"
  ]), Ca(
    "onCompositionEnd",
    "compositionend focusout keydown keypress keyup mousedown".split(" ")
  ), Ca(
    "onCompositionStart",
    "compositionstart focusout keydown keypress keyup mousedown".split(" ")
  ), Ca(
    "onCompositionUpdate",
    "compositionupdate focusout keydown keypress keyup mousedown".split(" ")
  );
  var Zi = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(
    " "
  ), uy = new Set(
    "beforetoggle cancel close invalid load scroll scrollend toggle".split(" ").concat(Zi)
  );
  function G0(e, t) {
    t = (t & 4) !== 0;
    for (var l = 0; l < e.length; l++) {
      var a = e[l], n = a.event;
      a = a.listeners;
      e: {
        var i = void 0;
        if (t)
          for (var d = a.length - 1; 0 <= d; d--) {
            var b = a[d], M = b.instance, k = b.currentTarget;
            if (b = b.listener, M !== i && n.isPropagationStopped())
              break e;
            i = b, n.currentTarget = k;
            try {
              i(n);
            } catch (Q) {
              Vr(Q);
            }
            n.currentTarget = null, i = M;
          }
        else
          for (d = 0; d < a.length; d++) {
            if (b = a[d], M = b.instance, k = b.currentTarget, b = b.listener, M !== i && n.isPropagationStopped())
              break e;
            i = b, n.currentTarget = k;
            try {
              i(n);
            } catch (Q) {
              Vr(Q);
            }
            n.currentTarget = null, i = M;
          }
      }
    }
  }
  function Ue(e, t) {
    var l = t[Mf];
    l === void 0 && (l = t[Mf] = /* @__PURE__ */ new Set());
    var a = e + "__bubble";
    l.has(a) || (Y0(t, e, 2, !1), l.add(a));
  }
  function Gu(e, t, l) {
    var a = 0;
    t && (a |= 4), Y0(
      l,
      e,
      a,
      t
    );
  }
  var Xo = "_reactListening" + Math.random().toString(36).slice(2);
  function Yu(e) {
    if (!e[Xo]) {
      e[Xo] = !0, Af.forEach(function(l) {
        l !== "selectionchange" && (uy.has(l) || Gu(l, !1, e), Gu(l, !0, e));
      });
      var t = e.nodeType === 9 ? e : e.ownerDocument;
      t === null || t[Xo] || (t[Xo] = !0, Gu("selectionchange", !1, t));
    }
  }
  function Y0(e, t, l, a) {
    switch (Cp(t)) {
      case 2:
        var n = lx;
        break;
      case 8:
        n = ax;
        break;
      default:
        n = sd;
    }
    l = n.bind(
      null,
      t,
      l,
      e
    ), n = void 0, !Fs || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (n = !0), a ? n !== void 0 ? e.addEventListener(t, l, {
      capture: !0,
      passive: n
    }) : e.addEventListener(t, l, !0) : n !== void 0 ? e.addEventListener(t, l, {
      passive: n
    }) : e.addEventListener(t, l, !1);
  }
  function Xu(e, t, l, a, n) {
    var i = a;
    if ((t & 1) === 0 && (t & 2) === 0 && a !== null)
      e: for (; ; ) {
        if (a === null) return;
        var d = a.tag;
        if (d === 3 || d === 4) {
          var b = a.stateNode.containerInfo;
          if (b === n) break;
          if (d === 4)
            for (d = a.return; d !== null; ) {
              var M = d.tag;
              if ((M === 3 || M === 4) && d.stateNode.containerInfo === n)
                return;
              d = d.return;
            }
          for (; b !== null; ) {
            if (d = Ra(b), d === null) return;
            if (M = d.tag, M === 5 || M === 6 || M === 26 || M === 27) {
              a = i = d;
              continue e;
            }
            b = b.parentNode;
          }
        }
        a = a.return;
      }
    Yf(function() {
      var k = i, Q = Ks(l), te = [];
      e: {
        var H = mg.get(e);
        if (H !== void 0) {
          var G = Gr, fe = e;
          switch (e) {
            case "keypress":
              if (kr(l) === 0) break e;
            case "keydown":
            case "keyup":
              G = Kv;
              break;
            case "focusin":
              fe = "focus", G = ec;
              break;
            case "focusout":
              fe = "blur", G = ec;
              break;
            case "beforeblur":
            case "afterblur":
              G = ec;
              break;
            case "click":
              if (l.button === 2) break e;
            case "auxclick":
            case "dblclick":
            case "mousedown":
            case "mousemove":
            case "mouseup":
            case "mouseout":
            case "mouseover":
            case "contextmenu":
              G = $f;
              break;
            case "drag":
            case "dragend":
            case "dragenter":
            case "dragexit":
            case "dragleave":
            case "dragover":
            case "dragstart":
            case "drop":
              G = Hv;
              break;
            case "touchcancel":
            case "touchend":
            case "touchmove":
            case "touchstart":
              G = Pv;
              break;
            case fg:
            case gg:
            case hg:
              G = kv;
              break;
            case pg:
              G = tb;
              break;
            case "scroll":
            case "scrollend":
              G = Dv;
              break;
            case "wheel":
              G = ab;
              break;
            case "copy":
            case "cut":
            case "paste":
              G = Gv;
              break;
            case "gotpointercapture":
            case "lostpointercapture":
            case "pointercancel":
            case "pointerdown":
            case "pointermove":
            case "pointerout":
            case "pointerover":
            case "pointerup":
              G = Zf;
              break;
            case "submit":
              G = Wv;
              break;
            case "toggle":
            case "beforetoggle":
              G = ib;
          }
          var ve = (t & 4) !== 0, Ae = !ve && (e === "scroll" || e === "scrollend"), B = ve ? H !== null ? H + "Capture" : null : H;
          ve = [];
          for (var D = k, q; D !== null; ) {
            var ee = D;
            if (q = ee.stateNode, ee = ee.tag, ee !== 5 && ee !== 26 && ee !== 27 || q === null || B === null || (ee = pi(D, B), ee != null && ve.push(
              Ki(D, ee, q)
            )), Ae) break;
            D = D.return;
          }
          0 < ve.length && (H = new G(
            H,
            fe,
            null,
            l,
            Q
          ), te.push({ event: H, listeners: ve }));
        }
      }
      if ((t & 7) === 0) {
        e: {
          if (G = e === "mouseover" || e === "pointerover", H = e === "mouseout" || e === "pointerout", G && l !== Zs && (fe = l.relatedTarget || l.fromElement) && (Ra(fe) || fe[sn]))
            break e;
          (H || G) && (fe = Q.window === Q ? Q : (G = Q.ownerDocument) ? G.defaultView || G.parentWindow : window, H ? (G = l.relatedTarget || l.toElement, H = k, G = G ? Ra(G) : null, G !== null && (Ae = f(G), ve = G.tag, G !== Ae || ve !== 5 && ve !== 27 && ve !== 6) && (G = null)) : (H = null, G = k), H !== G && (ve = $f, ee = "onMouseLeave", B = "onMouseEnter", D = "mouse", (e === "pointerout" || e === "pointerover") && (ve = Zf, ee = "onPointerLeave", B = "onPointerEnter", D = "pointer"), Ae = H == null ? fe : hi(H), q = G == null ? fe : hi(G), fe = new ve(
            ee,
            D + "leave",
            H,
            l,
            Q
          ), fe.target = Ae, fe.relatedTarget = q, ee = null, Ra(Q) === k && (ve = new ve(
            B,
            D + "enter",
            G,
            l,
            Q
          ), ve.target = q, ve.relatedTarget = Ae, ee = ve), Ae = ee, ve = H && G ? C(
            H,
            G,
            dy
          ) : null, H !== null && X0(
            te,
            fe,
            H,
            ve,
            !1
          ), G !== null && Ae !== null && X0(
            te,
            Ae,
            G,
            ve,
            !0
          )));
        }
        e: {
          if (H = k ? hi(k) : window, G = H.nodeName && H.nodeName.toLowerCase(), G === "select" || G === "input" && H.type === "file")
            var pe = tg;
          else if (Pf(H))
            if (lg)
              pe = pb;
            else {
              pe = gb;
              var Be = fb;
            }
          else
            G = H.nodeName, !G || G.toLowerCase() !== "input" || H.type !== "checkbox" && H.type !== "radio" ? k && Qs(k.elementType) && (pe = tg) : pe = hb;
          if (pe && (pe = pe(e, k))) {
            eg(
              te,
              pe,
              l,
              Q
            );
            break e;
          }
          Be && Be(e, H, k);
        }
        switch (Be = k ? hi(k) : window, e) {
          case "focusin":
            (Pf(Be) || Be.contentEditable === "true") && (vn = Be, oc = k, Ei = null);
            break;
          case "focusout":
            Ei = oc = vn = null;
            break;
          case "mousedown":
            sc = !0;
            break;
          case "contextmenu":
          case "mouseup":
          case "dragend":
            sc = !1, ug(te, l, Q);
            break;
          case "selectionchange":
            if (vb) break;
          case "keydown":
          case "keyup":
            ug(te, l, Q);
        }
        var ye;
        if (lc)
          e: {
            switch (e) {
              case "compositionstart":
                var we = "onCompositionStart";
                break e;
              case "compositionend":
                we = "onCompositionEnd";
                break e;
              case "compositionupdate":
                we = "onCompositionUpdate";
                break e;
            }
            we = void 0;
          }
        else
          mn ? Wf(e, l) && (we = "onCompositionEnd") : e === "keydown" && l.keyCode === 229 && (we = "onCompositionStart");
        we && (Kf && l.locale !== "ko" && (mn || we !== "onCompositionStart" ? we === "onCompositionEnd" && mn && (ye = Xf()) : (Fl = Q, Ws = "value" in Fl ? Fl.value : Fl.textContent, mn = !0)), Be = Vo(k, we), 0 < Be.length && (we = new Qf(
          we,
          e,
          null,
          l,
          Q
        ), te.push({ event: we, listeners: Be }), ye ? we.data = ye : (ye = If(l), ye !== null && (we.data = ye)))), (ye = ob ? sb(e, l) : cb(e, l)) && (we = Vo(k, "onBeforeInput"), 0 < we.length && (Be = new Qf(
          "onBeforeInput",
          "beforeinput",
          null,
          l,
          Q
        ), te.push({
          event: Be,
          listeners: we
        }), Be.data = ye)), oy(
          te,
          e,
          k,
          l,
          Q
        );
      }
      G0(te, t);
    });
  }
  function Ki(e, t, l) {
    return {
      instance: e,
      listener: t,
      currentTarget: l
    };
  }
  function Vo(e, t) {
    for (var l = t + "Capture", a = []; e !== null; ) {
      var n = e, i = n.stateNode;
      if (n = n.tag, n !== 5 && n !== 26 && n !== 27 || i === null || (n = pi(e, l), n != null && a.unshift(
        Ki(e, n, i)
      ), n = pi(e, t), n != null && a.push(
        Ki(e, n, i)
      )), e.tag === 3) return a;
      e = e.return;
    }
    return [];
  }
  function dy(e) {
    if (e === null) return null;
    do
      e = e.return;
    while (e && e.tag !== 5 && e.tag !== 27);
    return e || null;
  }
  function X0(e, t, l, a, n) {
    for (var i = t._reactName, d = []; l !== null && l !== a; ) {
      var b = l, M = b.alternate, k = b.stateNode;
      if (b = b.tag, M !== null && M === a) break;
      b !== 5 && b !== 26 && b !== 27 || k === null || (M = k, n ? (k = pi(l, i), k != null && d.unshift(
        Ki(l, k, M)
      )) : n || (k = pi(l, i), k != null && d.push(
        Ki(l, k, M)
      ))), l = l.return;
    }
    d.length !== 0 && e.push({ event: t, listeners: d });
  }
  var fy = /\r\n?/g, gy = /\u0000|\uFFFD/g;
  function V0(e) {
    return (typeof e == "string" ? e : "" + e).replace(fy, `
`).replace(gy, "");
  }
  function $0(e, t) {
    return t = V0(t), V0(e) === t;
  }
  function $e(e, t, l, a, n, i) {
    switch (l) {
      case "children":
        if (typeof a == "string")
          t === "body" || t === "textarea" && a === "" || gn(e, a);
        else if (typeof a == "number" || typeof a == "bigint")
          t !== "body" && gn(e, "" + a);
        else return;
        break;
      case "className":
        Hr(e, "class", a);
        break;
      case "tabIndex":
        Hr(e, "tabindex", a);
        break;
      case "dir":
      case "role":
      case "viewBox":
      case "width":
      case "height":
        Hr(e, l, a);
        break;
      case "style":
        qf(e, a, i);
        return;
      case "data":
        if (t !== "object") {
          Hr(e, "data", a);
          break;
        }
      case "src":
      case "href":
        if (a === "" && (t !== "a" || l !== "href")) {
          e.removeAttribute(l);
          break;
        }
        if (a == null || typeof a == "function" || typeof a == "symbol" || typeof a == "boolean") {
          e.removeAttribute(l);
          break;
        }
        a = Lr(a), e.setAttribute(l, a);
        break;
      case "action":
      case "formAction":
        if (typeof a == "function") {
          e.setAttribute(
            l,
            "javascript:throw new Error('A React form was unexpectedly submitted. If you called form.submit() manually, consider using form.requestSubmit() instead. If you\\'re trying to use event.stopPropagation() in a submit event handler, consider also calling event.preventDefault().')"
          );
          break;
        } else
          typeof i == "function" && (l === "formAction" ? (t !== "input" && $e(e, t, "name", n.name, n, null), $e(
            e,
            t,
            "formEncType",
            n.formEncType,
            n,
            null
          ), $e(
            e,
            t,
            "formMethod",
            n.formMethod,
            n,
            null
          ), $e(
            e,
            t,
            "formTarget",
            n.formTarget,
            n,
            null
          )) : ($e(e, t, "encType", n.encType, n, null), $e(e, t, "method", n.method, n, null), $e(e, t, "target", n.target, n, null)));
        if (a == null || typeof a == "symbol" || typeof a == "boolean") {
          e.removeAttribute(l);
          break;
        }
        a = Lr(a), e.setAttribute(l, a);
        break;
      case "onClick":
        a != null && (e.onclick = ml);
        return;
      case "onScroll":
        a != null && Ue("scroll", e);
        return;
      case "onScrollEnd":
        a != null && Ue("scrollend", e);
        return;
      case "dangerouslySetInnerHTML":
        if (a != null) {
          if (typeof a != "object" || !("__html" in a))
            throw Error(c(61));
          if (l = a.__html, l != null) {
            if (n.children != null) throw Error(c(60));
            i?.__html !== l && (e.innerHTML = l);
          }
        }
        break;
      case "multiple":
        e.multiple = a && typeof a != "function" && typeof a != "symbol";
        break;
      case "muted":
        e.muted = a && typeof a != "function" && typeof a != "symbol";
        break;
      case "suppressContentEditableWarning":
      case "suppressHydrationWarning":
      case "defaultValue":
      case "defaultChecked":
      case "innerHTML":
      case "ref":
        break;
      case "autoFocus":
        break;
      case "xlinkHref":
        if (a == null || typeof a == "function" || typeof a == "boolean" || typeof a == "symbol") {
          e.removeAttribute("xlink:href");
          break;
        }
        l = Lr(a), e.setAttributeNS(
          "http://www.w3.org/1999/xlink",
          "xlink:href",
          l
        );
        break;
      case "contentEditable":
      case "spellCheck":
      case "draggable":
      case "value":
      case "autoReverse":
      case "externalResourcesRequired":
      case "focusable":
      case "preserveAlpha":
        a != null && typeof a != "function" && typeof a != "symbol" ? e.setAttribute(l, a) : e.removeAttribute(l);
        break;
      case "inert":
      case "allowFullScreen":
      case "async":
      case "autoPlay":
      case "controls":
      case "credentialless":
      case "default":
      case "defer":
      case "disabled":
      case "disablePictureInPicture":
      case "disableRemotePlayback":
      case "formNoValidate":
      case "hidden":
      case "loop":
      case "noModule":
      case "noValidate":
      case "open":
      case "playsInline":
      case "readOnly":
      case "required":
      case "reversed":
      case "scoped":
      case "seamless":
      case "itemScope":
        a && typeof a != "function" && typeof a != "symbol" ? e.setAttribute(l, "") : e.removeAttribute(l);
        break;
      case "capture":
      case "download":
        a === !0 ? e.setAttribute(l, "") : a !== !1 && a != null && typeof a != "function" && typeof a != "symbol" ? e.setAttribute(l, a) : e.removeAttribute(l);
        break;
      case "cols":
      case "rows":
      case "size":
      case "span":
        a != null && typeof a != "function" && typeof a != "symbol" && !isNaN(a) && 1 <= a ? e.setAttribute(l, a) : e.removeAttribute(l);
        break;
      case "rowSpan":
      case "start":
        a == null || typeof a == "function" || typeof a == "symbol" || isNaN(a) ? e.removeAttribute(l) : e.setAttribute(l, a);
        break;
      case "popover":
        Ue("beforetoggle", e), Ue("toggle", e), Ur(e, "popover", a);
        break;
      case "xlinkActuate":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:actuate",
          a
        );
        break;
      case "xlinkArcrole":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:arcrole",
          a
        );
        break;
      case "xlinkRole":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:role",
          a
        );
        break;
      case "xlinkShow":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:show",
          a
        );
        break;
      case "xlinkTitle":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:title",
          a
        );
        break;
      case "xlinkType":
        Ol(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:type",
          a
        );
        break;
      case "xmlBase":
        Ol(
          e,
          "http://www.w3.org/XML/1998/namespace",
          "xml:base",
          a
        );
        break;
      case "xmlLang":
        Ol(
          e,
          "http://www.w3.org/XML/1998/namespace",
          "xml:lang",
          a
        );
        break;
      case "xmlSpace":
        Ol(
          e,
          "http://www.w3.org/XML/1998/namespace",
          "xml:space",
          a
        );
        break;
      case "is":
        Ur(e, "is", a);
        break;
      case "innerText":
      case "textContent":
        return;
      default:
        if (!(2 < l.length) || l[0] !== "o" && l[0] !== "O" || l[1] !== "n" && l[1] !== "N")
          l = jv.get(l) || l, Ur(e, l, a);
        else return;
    }
    qe = !0;
  }
  function Vu(e, t, l, a, n, i) {
    switch (l) {
      case "style":
        qf(e, a, i);
        return;
      case "dangerouslySetInnerHTML":
        if (a != null) {
          if (typeof a != "object" || !("__html" in a))
            throw Error(c(61));
          if (l = a.__html, l != null) {
            if (n.children != null) throw Error(c(60));
            i?.__html !== l && (e.innerHTML = l);
          }
        }
        break;
      case "children":
        if (typeof a == "string") gn(e, a);
        else if (typeof a == "number" || typeof a == "bigint")
          gn(e, "" + a);
        else return;
        break;
      case "onScroll":
        a != null && Ue("scroll", e);
        return;
      case "onScrollEnd":
        a != null && Ue("scrollend", e);
        return;
      case "onClick":
        a != null && (e.onclick = ml);
        return;
      case "suppressContentEditableWarning":
      case "suppressHydrationWarning":
      case "innerHTML":
      case "ref":
        return;
      case "innerText":
      case "textContent":
        return;
      default:
        if (!Rf.hasOwnProperty(l))
          e: {
            if (l[0] === "o" && l[1] === "n" && (n = l.endsWith("Capture"), i = l.slice(2, n ? l.length - 7 : void 0), t = e[Rt] || null, t = t != null ? t[l] : null, typeof t == "function" && e.removeEventListener(i, t, n), typeof a == "function")) {
              typeof t != "function" && t !== null && (l in e ? e[l] = null : e.hasAttribute(l) && e.removeAttribute(l)), e.addEventListener(i, a, n);
              break e;
            }
            qe = !0, l in e ? e[l] = a : a === !0 ? e.setAttribute(l, "") : Ur(e, l, a);
          }
        return;
    }
    qe = !0;
  }
  function St(e, t, l) {
    switch (t) {
      case "div":
      case "span":
      case "svg":
      case "path":
      case "a":
      case "g":
      case "p":
      case "li":
        break;
      case "img":
        Ue("error", e), Ue("load", e);
        var a = !1, n = !1, i;
        for (i in l)
          if (l.hasOwnProperty(i)) {
            var d = l[i];
            if (d != null)
              switch (i) {
                case "src":
                  a = !0;
                  break;
                case "srcSet":
                  n = !0;
                  break;
                case "children":
                case "dangerouslySetInnerHTML":
                  throw Error(c(137, t));
                default:
                  $e(e, t, i, d, l, null);
              }
          }
        n && $e(e, t, "srcSet", l.srcSet, l, null), a && $e(e, t, "src", l.src, l, null);
        return;
      case "input":
        Ue("invalid", e);
        var b = i = d = n = null, M = null, k = null;
        for (a in l)
          if (l.hasOwnProperty(a)) {
            var Q = l[a];
            if (Q != null)
              switch (a) {
                case "name":
                  n = Q;
                  break;
                case "type":
                  d = Q;
                  break;
                case "checked":
                  M = Q;
                  break;
                case "defaultChecked":
                  k = Q;
                  break;
                case "value":
                  i = Q;
                  break;
                case "defaultValue":
                  b = Q;
                  break;
                case "children":
                case "dangerouslySetInnerHTML":
                  if (Q != null)
                    throw Error(c(137, t));
                  break;
                default:
                  $e(e, t, a, Q, l, null);
              }
          }
        Hf(
          e,
          i,
          b,
          M,
          k,
          d,
          n,
          !1
        );
        return;
      case "select":
        Ue("invalid", e), a = d = i = null;
        for (n in l)
          if (l.hasOwnProperty(n) && (b = l[n], b != null))
            switch (n) {
              case "value":
                i = b;
                break;
              case "defaultValue":
                d = b;
                break;
              case "multiple":
                a = b;
              default:
                $e(e, t, n, b, l, null);
            }
        t = i, l = d, e.multiple = !!a, t != null ? fn(e, !!a, t, !1) : l != null && fn(e, !!a, l, !0);
        return;
      case "textarea":
        Ue("invalid", e), i = n = a = null;
        for (d in l)
          if (l.hasOwnProperty(d) && (b = l[d], b != null))
            switch (d) {
              case "value":
                a = b;
                break;
              case "defaultValue":
                n = b;
                break;
              case "children":
                i = b;
                break;
              case "dangerouslySetInnerHTML":
                if (b != null) throw Error(c(91));
                break;
              default:
                $e(e, t, d, b, l, null);
            }
        Bf(e, a, n, i);
        return;
      case "option":
        for (M in l)
          l.hasOwnProperty(M) && (a = l[M], a != null) && (M === "selected" ? e.selected = a && typeof a != "function" && typeof a != "symbol" : $e(e, t, M, a, l, null));
        return;
      case "dialog":
        Ue("beforetoggle", e), Ue("toggle", e), Ue("cancel", e), Ue("close", e);
        break;
      case "iframe":
      case "object":
        Ue("load", e);
        break;
      case "video":
      case "audio":
        for (a = 0; a < Zi.length; a++)
          Ue(Zi[a], e);
        break;
      case "image":
        Ue("error", e), Ue("load", e);
        break;
      case "details":
        Ue("toggle", e);
        break;
      case "embed":
      case "source":
      case "link":
        Ue("error", e), Ue("load", e);
      case "area":
      case "base":
      case "br":
      case "col":
      case "hr":
      case "keygen":
      case "meta":
      case "param":
      case "track":
      case "wbr":
      case "menuitem":
        for (k in l)
          if (l.hasOwnProperty(k) && (a = l[k], a != null))
            switch (k) {
              case "children":
              case "dangerouslySetInnerHTML":
                throw Error(c(137, t));
              default:
                $e(e, t, k, a, l, null);
            }
        return;
      default:
        if (Qs(t)) {
          for (Q in l)
            l.hasOwnProperty(Q) && (a = l[Q], a !== void 0 && Vu(
              e,
              t,
              Q,
              a,
              l,
              void 0
            ));
          return;
        }
    }
    for (b in l)
      l.hasOwnProperty(b) && (a = l[b], a != null && $e(e, t, b, a, l, null));
  }
  var hy = {};
  function py(e, t, l, a) {
    switch (t) {
      case "div":
      case "span":
      case "svg":
      case "path":
      case "a":
      case "g":
      case "p":
      case "li":
        break;
      case "input":
        var n = null, i = null, d = null, b = null, M = null, k = null, Q = null;
        for (G in l) {
          var te = l[G];
          if (l.hasOwnProperty(G) && te != null)
            switch (G) {
              case "checked":
                break;
              case "value":
                break;
              case "defaultValue":
                M = te;
              default:
                a.hasOwnProperty(G) || $e(e, t, G, null, a, te);
            }
        }
        for (var H in a) {
          var G = a[H];
          if (te = l[H], a.hasOwnProperty(H) && (G != null || te != null))
            switch (H) {
              case "type":
                G !== te && (qe = !0), i = G;
                break;
              case "name":
                G !== te && (qe = !0), n = G;
                break;
              case "checked":
                G !== te && (qe = !0), k = G;
                break;
              case "defaultChecked":
                G !== te && (qe = !0), Q = G;
                break;
              case "value":
                G !== te && (qe = !0), d = G;
                break;
              case "defaultValue":
                G !== te && (qe = !0), b = G;
                break;
              case "children":
              case "dangerouslySetInnerHTML":
                if (G != null)
                  throw Error(c(137, t));
                break;
              default:
                G !== te && $e(
                  e,
                  t,
                  H,
                  G,
                  a,
                  te
                );
            }
        }
        Vs(
          e,
          d,
          b,
          M,
          k,
          Q,
          i,
          n
        );
        return;
      case "select":
        G = d = b = H = null;
        for (i in l)
          if (M = l[i], l.hasOwnProperty(i) && M != null)
            switch (i) {
              case "value":
                break;
              case "multiple":
                G = M;
              default:
                a.hasOwnProperty(i) || $e(
                  e,
                  t,
                  i,
                  null,
                  a,
                  M
                );
            }
        for (n in a)
          if (i = a[n], M = l[n], a.hasOwnProperty(n) && (i != null || M != null))
            switch (n) {
              case "value":
                i !== M && (qe = !0), H = i;
                break;
              case "defaultValue":
                i !== M && (qe = !0), b = i;
                break;
              case "multiple":
                i !== M && (qe = !0), d = i;
              default:
                i !== M && $e(
                  e,
                  t,
                  n,
                  i,
                  a,
                  M
                );
            }
        t = b, l = d, a = G, H != null ? fn(e, !!l, H, !1) : !!a != !!l && (t != null ? fn(e, !!l, t, !0) : fn(e, !!l, l ? [] : "", !1));
        return;
      case "textarea":
        G = H = null;
        for (b in l)
          if (n = l[b], l.hasOwnProperty(b) && n != null && !a.hasOwnProperty(b))
            switch (b) {
              case "value":
                break;
              case "children":
                break;
              default:
                $e(e, t, b, null, a, n);
            }
        for (d in a)
          if (n = a[d], i = l[d], a.hasOwnProperty(d) && (n != null || i != null))
            switch (d) {
              case "value":
                n !== i && (qe = !0), H = n;
                break;
              case "defaultValue":
                n !== i && (qe = !0), G = n;
                break;
              case "children":
                break;
              case "dangerouslySetInnerHTML":
                if (n != null) throw Error(c(91));
                break;
              default:
                n !== i && $e(e, t, d, n, a, i);
            }
        Lf(e, H, G);
        return;
      case "option":
        for (var fe in l)
          H = l[fe], l.hasOwnProperty(fe) && H != null && !a.hasOwnProperty(fe) && (fe === "selected" ? e.selected = !1 : $e(
            e,
            t,
            fe,
            null,
            a,
            H
          ));
        for (M in a)
          H = a[M], G = l[M], a.hasOwnProperty(M) && H !== G && (H != null || G != null) && (M === "selected" ? (H !== G && (qe = !0), e.selected = H && typeof H != "function" && typeof H != "symbol") : $e(
            e,
            t,
            M,
            H,
            a,
            G
          ));
        return;
      case "img":
      case "link":
      case "area":
      case "base":
      case "br":
      case "col":
      case "embed":
      case "hr":
      case "keygen":
      case "meta":
      case "param":
      case "source":
      case "track":
      case "wbr":
      case "menuitem":
        for (var ve in l)
          H = l[ve], l.hasOwnProperty(ve) && H != null && !a.hasOwnProperty(ve) && $e(e, t, ve, null, a, H);
        for (k in a)
          if (H = a[k], G = l[k], a.hasOwnProperty(k) && H !== G && (H != null || G != null))
            switch (k) {
              case "children":
              case "dangerouslySetInnerHTML":
                if (H != null)
                  throw Error(c(137, t));
                break;
              default:
                $e(
                  e,
                  t,
                  k,
                  H,
                  a,
                  G
                );
            }
        return;
      default:
        if (Qs(t)) {
          for (var Ae in l)
            H = l[Ae], l.hasOwnProperty(Ae) && H !== void 0 && !a.hasOwnProperty(Ae) && Vu(
              e,
              t,
              Ae,
              void 0,
              a,
              H
            );
          for (Q in a)
            H = a[Q], G = l[Q], !a.hasOwnProperty(Q) || H === G || H === void 0 && G === void 0 || Vu(
              e,
              t,
              Q,
              H,
              a,
              G
            );
          return;
        }
    }
    for (var B in l)
      H = l[B], l.hasOwnProperty(B) && H != null && !a.hasOwnProperty(B) && $e(e, t, B, null, a, H);
    for (te in a)
      H = a[te], G = l[te], !a.hasOwnProperty(te) || H === G || H == null && G == null || $e(e, t, te, H, a, G);
  }
  function Q0(e) {
    switch (e) {
      case "css":
      case "script":
      case "font":
      case "img":
      case "image":
      case "input":
      case "link":
        return !0;
      default:
        return !1;
    }
  }
  function my() {
    if (typeof performance.getEntriesByType == "function") {
      for (var e = 0, t = 0, l = performance.getEntriesByType("resource"), a = 0; a < l.length; a++) {
        var n = l[a], i = n.transferSize, d = n.initiatorType, b = n.duration;
        if (i && b && Q0(d)) {
          for (d = 0, b = n.responseEnd, a += 1; a < l.length; a++) {
            var M = l[a], k = M.startTime;
            if (k > b) break;
            var Q = M.transferSize, te = M.initiatorType;
            Q && Q0(te) && (M = M.responseEnd, d += Q * (M < b ? 1 : (b - k) / (M - k)));
          }
          if (--a, t += 8 * (i + d) / (n.duration / 1e3), e++, 10 < e) break;
        }
      }
      if (0 < e) return t / e / 1e6;
    }
    return navigator.connection && (e = navigator.connection.downlink, typeof e == "number") ? e : 5;
  }
  var $u = null, Qu = null;
  function Ji(e) {
    return e.nodeType === 9 ? e : e.ownerDocument;
  }
  function Z0(e) {
    switch (e) {
      case "http://www.w3.org/2000/svg":
        return 1;
      case "http://www.w3.org/1998/Math/MathML":
        return 2;
      default:
        return 0;
    }
  }
  function K0(e, t) {
    if (e === 0)
      switch (t) {
        case "svg":
          return 1;
        case "math":
          return 2;
        default:
          return 0;
      }
    return e === 1 && t === "foreignObject" ? 0 : e;
  }
  function J0(e, t, l, a) {
    return l = Ji(
      l
    ).createElement(e), l[vt] = a, l[Rt] = t, St(l, e, t), ft(l), l;
  }
  function Zu(e, t) {
    return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.children == "bigint" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
  }
  var Ku = null;
  function vy() {
    var e = window.event;
    return e && e.type === "popstate" ? e === Ku ? !1 : (Ku = e, !0) : (Ku = null, !1);
  }
  var Ju = typeof setTimeout == "function" ? setTimeout : void 0, by = typeof clearTimeout == "function" ? clearTimeout : void 0, F0 = typeof Promise == "function" ? Promise : void 0, W0 = typeof requestAnimationFrame == "function" ? requestAnimationFrame : Ju, yy = typeof queueMicrotask == "function" ? queueMicrotask : typeof F0 < "u" ? function(e) {
    return F0.resolve(null).then(e).catch(xy);
  } : Ju;
  function xy(e) {
    setTimeout(function() {
      throw e;
    });
  }
  function ma(e) {
    return e === "head";
  }
  function I0(e, t) {
    var l = t, a = 0;
    do {
      var n = l.nextSibling;
      if (e.removeChild(l), n && n.nodeType === 8)
        if (l = n.data, l === "/$" || l === "/&") {
          if (a === 0) {
            e.removeChild(n), Fn(t);
            return;
          }
          a--;
        } else if (l === "$" || l === "$?" || l === "$~" || l === "$!" || l === "&")
          a++;
        else if (l === "html")
          ad(
            e.ownerDocument.documentElement
          );
        else if (l === "head") {
          l = e.ownerDocument.head, ad(l);
          for (var i = l.firstChild; i; ) {
            var d = i.nextSibling, b = i.nodeName;
            i[gi] || b === "SCRIPT" || b === "STYLE" || b === "LINK" && i.rel.toLowerCase() === "stylesheet" || l.removeChild(i), i = d;
          }
        } else
          l === "body" && ad(e.ownerDocument.body);
      l = n;
    } while (l);
    Fn(t);
  }
  function P0(e, t) {
    var l = e;
    e = 0;
    do {
      var a = l.nextSibling;
      if (l.nodeType === 1 ? t ? (l._stashedDisplay = l.style.display, l.style.display = "none") : (l.style.display = l._stashedDisplay || "", l.getAttribute("style") === "" && l.removeAttribute("style")) : l.nodeType === 3 && (t ? (l._stashedText = l.nodeValue, l.nodeValue = "") : l.nodeValue = l._stashedText || ""), a && a.nodeType === 8)
        if (l = a.data, l === "/$") {
          if (e === 0) break;
          e--;
        } else
          l !== "$" && l !== "$?" && l !== "$~" && l !== "$!" || e++;
      l = a;
    } while (l);
  }
  function ep(e, t, l) {
    if (t = CSS.escape(t) !== t ? "r-" + btoa(t).replace(/=/g, "") : t, e.style.viewTransitionName = t, l != null && (e.style.viewTransitionClass = l), l = getComputedStyle(e), l.display === "inline") {
      if (t = e.getClientRects(), t.length === 1) var a = 1;
      else
        for (var n = a = 0; n < t.length; n++) {
          var i = t[n];
          0 < i.width && 0 < i.height && a++;
        }
      a === 1 && (e = e.style, e.display = t.length === 1 ? "inline-block" : "block", e.marginTop = "-" + l.paddingTop, e.marginBottom = "-" + l.paddingBottom);
    }
  }
  function tp(e, t) {
    e = e.style, t = t.style;
    var l = t != null ? t.hasOwnProperty("viewTransitionName") ? t.viewTransitionName : t.hasOwnProperty("view-transition-name") ? t["view-transition-name"] : null : null;
    e.viewTransitionName = l == null || typeof l == "boolean" ? "" : ("" + l).trim(), l = t != null ? t.hasOwnProperty("viewTransitionClass") ? t.viewTransitionClass : t.hasOwnProperty("view-transition-class") ? t["view-transition-class"] : null : null, e.viewTransitionClass = l == null || typeof l == "boolean" ? "" : ("" + l).trim(), e.display === "inline-block" && (t == null ? e.display = e.margin = "" : (l = t.display, e.display = l == null || typeof l == "boolean" ? "" : l, l = t.margin, l != null ? e.margin = l : (l = t.hasOwnProperty("marginTop") ? t.marginTop : t["margin-top"], e.marginTop = l == null || typeof l == "boolean" ? "" : l, t = t.hasOwnProperty("marginBottom") ? t.marginBottom : t["margin-bottom"], e.marginBottom = t == null || typeof t == "boolean" ? "" : t)));
  }
  function wy(e, t, l) {
    return l = l.ownerDocument.defaultView, {
      rect: e,
      abs: t.position === "absolute" || t.position === "fixed",
      clip: t.clipPath !== "none" || t.overflow !== "visible" || t.filter !== "none" || t.mask !== "none" || t.mask !== "none" || t.borderRadius !== "0px",
      view: 0 <= e.bottom && 0 <= e.right && e.top <= l.innerHeight && e.left <= l.innerWidth
    };
  }
  function Fu(e) {
    var t = e.getBoundingClientRect(), l = getComputedStyle(e);
    return wy(t, l, e);
  }
  function Sy(e) {
    return e.documentElement.clientHeight;
  }
  function Ey(e) {
    this.addEventListener("load", e), this.addEventListener("error", e);
  }
  function Ty(e, t, l, a, n, i, d, b, M) {
    var k = t.nodeType === 9 ? t : t.ownerDocument;
    try {
      var Q = k.startViewTransition({
        update: function() {
          var H = k.defaultView, G = H.navigation && H.navigation.transition, fe = k.fonts.status;
          a();
          var ve = [];
          if (fe === "loaded" && (Sy(k), k.fonts.status === "loading" && ve.push(k.fonts.ready)), fe = ve.length, e !== null)
            for (var Ae = e.suspenseyImages, B = 0, D = 0; D < Ae.length; D++) {
              var q = Ae[D];
              if (!q.complete) {
                var ee = q.getBoundingClientRect();
                if (0 < ee.bottom && 0 < ee.right && ee.top < H.innerHeight && ee.left < H.innerWidth) {
                  if (B += Sp(q), B > Zo) {
                    ve.length = fe;
                    break;
                  }
                  q = new Promise(
                    Ey.bind(q)
                  ), ve.push(q);
                }
              }
            }
          if (0 < ve.length)
            return H = Promise.race([
              Promise.all(ve),
              new Promise(function(pe) {
                return setTimeout(pe, 500);
              })
            ]).then(n, n), (G ? Promise.allSettled([G.finished, H]) : H).then(i, i);
          if (n(), G)
            return G.finished.then(
              i,
              i
            );
          i();
        },
        types: l
      });
      k.__reactViewTransition = Q;
      var te = [];
      return Q.ready.then(
        function() {
          for (var H = k.documentElement.getAnimations({
            subtree: !0
          }), G = 0; G < H.length; G++) {
            var fe = H[G], ve = fe.effect, Ae = ve.pseudoElement;
            if (Ae != null && Ae.startsWith("::view-transition")) {
              te.push(fe), fe = ve.getKeyframes();
              for (var B = Ae = void 0, D = !0, q = 0; q < fe.length; q++) {
                var ee = fe[q], pe = ee.width;
                if (Ae === void 0) Ae = pe;
                else if (Ae !== pe) {
                  D = !1;
                  break;
                }
                if (pe = ee.height, B === void 0) B = pe;
                else if (B !== pe) {
                  D = !1;
                  break;
                }
                delete ee.width, delete ee.height, ee.transform === "none" && delete ee.transform;
              }
              D && Ae !== void 0 && B !== void 0 && (ve.setKeyframes(fe), D = getComputedStyle(
                ve.target,
                ve.pseudoElement
              ), D.width !== Ae || D.height !== B) && (D = fe[0], D.width = Ae, D.height = B, D = fe[fe.length - 1], D.width = Ae, D.height = B, ve.setKeyframes(fe));
            }
          }
          d();
        },
        function(H) {
          k.__reactViewTransition === Q && (k.__reactViewTransition = null);
          try {
            typeof H == "object" && H !== null && H.name === "InvalidStateError" && (H.message === "View transition was skipped because document visibility state is hidden." || H.message === "Skipping view transition because document visibility state has become hidden." || H.message === "Skipping view transition because viewport size changed." || H.message === "Transition was aborted because of invalid state") && (H = null), H !== null && M(H);
          } finally {
            a(), n(), d();
          }
        }
      ), Q.finished.finally(function() {
        for (var H = 0; H < te.length; H++)
          te[H].cancel();
        k.__reactViewTransition === Q && (k.__reactViewTransition = null), b();
      }), Q;
    } catch {
      return a(), n(), d(), null;
    }
  }
  function Wa(e, t) {
    this._scope = document.documentElement, this._selector = "::view-transition-" + e + "(" + t + ")";
  }
  Wa.prototype.animate = function(e, t) {
    return t = typeof t == "number" ? { duration: t } : _({}, t), t.pseudoElement = this._selector, this._scope.animate(e, t);
  }, Wa.prototype.getAnimations = function() {
    for (var e = this._scope, t = this._selector, l = e.getAnimations({ subtree: !0 }), a = [], n = 0; n < l.length; n++) {
      var i = l[n].effect;
      i !== null && i.target === e && i.pseudoElement === t && a.push(l[n]);
    }
    return a;
  }, Wa.prototype.getComputedStyle = function() {
    return getComputedStyle(this._scope, this._selector);
  };
  function lp(e) {
    return {
      name: e,
      group: new Wa("group", e),
      imagePair: new Wa("image-pair", e),
      old: new Wa("old", e),
      new: new Wa("new", e)
    };
  }
  function Kt(e) {
    this._fragmentFiber = e, this._observers = this._eventListeners = null;
  }
  Kt.prototype.addEventListener = function(e, t, l) {
    var a = null, n = null;
    if (!(l != null && typeof l != "boolean" && (a = l.signal || null, a !== null && a.aborted))) {
      this._eventListeners === null && (this._eventListeners = []);
      var i = this._eventListeners;
      if (np(i, e, t, l) === -1) {
        var d = this, b = t;
        l != null && typeof l != "boolean" && l.once === !0 && (b = function(M) {
          d.removeEventListener(
            e,
            t,
            l
          ), typeof t == "function" ? t.call(this, M) : t.handleEvent(M);
        }), a !== null && (n = d.removeEventListener.bind(
          d,
          e,
          t,
          l
        ), a.addEventListener("abort", n, { once: !0 }), n = a.removeEventListener.bind(a, "abort", n)), a = Vn(l), i.push({
          type: e,
          listener: t,
          optionsOrUseCapture: l,
          attachedListener: b,
          cleanup: n
        }), p(
          this._fragmentFiber.child,
          !1,
          _y,
          e,
          b,
          a
        );
      }
      this._eventListeners = i;
    }
  };
  function _y(e, t, l, a) {
    return z(e).addEventListener(
      t,
      l,
      a
    ), !1;
  }
  Kt.prototype.removeEventListener = function(e, t, l) {
    var a = this._eventListeners;
    if (a !== null && (t = np(
      a,
      e,
      t,
      l
    ), t !== -1)) {
      var n = a[t];
      l = n.attachedListener;
      var i = n.cleanup;
      n = Vn(n.optionsOrUseCapture), p(
        this._fragmentFiber.child,
        !1,
        My,
        e,
        l,
        n
      ), a.splice(t, 1), i !== null && i();
    }
  };
  function My(e, t, l, a) {
    return z(e).removeEventListener(
      t,
      l,
      a
    ), !1;
  }
  function Vn(e) {
    return e != null && typeof e != "boolean" && (e.once === !0 || e.signal instanceof AbortSignal) ? { capture: e.capture, passive: e.passive } : e;
  }
  function ap(e) {
    return e == null ? "c=0" : typeof e == "boolean" ? "c=" + (e ? "1" : "0") : "c=" + (e.capture ? "1" : "0");
  }
  function np(e, t, l, a) {
    if (e.length === 0) return -1;
    a = ap(a);
    for (var n = 0; n < e.length; n++) {
      var i = e[n];
      if (i.type === t && i.listener === l && ap(i.optionsOrUseCapture) === a)
        return n;
    }
    return -1;
  }
  Kt.prototype.dispatchEvent = function(e) {
    var t = x(
      this._fragmentFiber
    );
    if (t === null) return !0;
    t = z(t);
    var l = this._eventListeners;
    if (l !== null && 0 < l.length || !e.bubbles) {
      var a = t.nodeType === 9 ? t.createComment("") : document.createTextNode("");
      if (l)
        for (var n = 0; n < l.length; n++) {
          var i = l[n];
          a.addEventListener(
            i.type,
            i.attachedListener,
            Vn(i.optionsOrUseCapture)
          );
        }
      if (t.appendChild(a), e = a.dispatchEvent(e), l)
        for (n = 0; n < l.length; n++)
          i = l[n], a.removeEventListener(
            i.type,
            i.attachedListener,
            Vn(i.optionsOrUseCapture)
          );
      return t.removeChild(a), e;
    }
    return t.dispatchEvent(e);
  }, Kt.prototype.focus = function(e) {
    p(
      this._fragmentFiber.child,
      !0,
      ip,
      e,
      void 0,
      void 0
    );
  };
  function ip(e, t) {
    return e.tag === 6 ? !1 : (e = z(e), By(e, t));
  }
  Kt.prototype.focusLast = function(e) {
    var t = [];
    p(
      this._fragmentFiber.child,
      !0,
      Wu,
      t,
      void 0,
      void 0
    );
    for (var l = t.length - 1; 0 <= l && !ip(t[l], e); l--) ;
  };
  function Wu(e, t) {
    return t.push(e), !1;
  }
  Kt.prototype.blur = function() {
    var e = x(
      this._fragmentFiber
    );
    e !== null && (e = z(e), e = Ji(e).activeElement, e !== null && p(
      this._fragmentFiber.child,
      !1,
      zy,
      e,
      void 0,
      void 0
    ));
  };
  function zy(e, t) {
    return e.tag === 6 ? !1 : (e = z(e), e === t || e.contains(t) ? (t.blur(), !0) : !1);
  }
  Kt.prototype.observeUsing = function(e) {
    this._observers === null && (this._observers = /* @__PURE__ */ new Set()), this._observers.add(e), p(
      this._fragmentFiber.child,
      !1,
      Ny,
      e,
      void 0,
      void 0
    );
  };
  function Ny(e, t) {
    return e.tag === 6 || (e = z(e), t.observe(e)), !1;
  }
  Kt.prototype.unobserveUsing = function(e) {
    var t = this._observers;
    if (t !== null && t.has(e)) {
      t.delete(e), p(
        this._fragmentFiber.child,
        !1,
        Ay,
        e,
        void 0,
        void 0
      );
      for (var l = t = 0; l < fl.length; l++) {
        var a = fl[l];
        a.fragmentInstance === this && a.observer === e ? e.unobserve(a.instance) : fl[t++] = a;
      }
      fl.length = t;
    }
  };
  function Ay(e, t) {
    return e.tag === 6 || (e = z(e), t.unobserve(e)), !1;
  }
  var fl = [], Iu = !1;
  function Ry(e, t, l) {
    fl.push({
      fragmentInstance: e,
      observer: t,
      instance: l
    }), Iu || (Iu = !0, ky(function() {
      Iu = !1;
      var a = fl;
      fl = [];
      for (var n = 0; n < a.length; n++) {
        var i = a[n];
        i.observer.unobserve(i.instance);
      }
    }));
  }
  Kt.prototype.getClientRects = function() {
    var e = [];
    return p(
      this._fragmentFiber.child,
      !1,
      Cy,
      e,
      void 0,
      void 0
    ), e;
  };
  function Cy(e, t) {
    if (e.tag === 6) {
      e = e.stateNode;
      var l = e.ownerDocument.createRange();
      l.selectNodeContents(e), t.push.apply(t, l.getClientRects());
    } else
      e = z(e), t.push.apply(t, e.getClientRects());
    return !1;
  }
  Kt.prototype.getRootNode = function(e) {
    var t = x(
      this._fragmentFiber
    );
    return t === null ? this : z(t).getRootNode(e);
  }, Kt.prototype.compareDocumentPosition = function(e) {
    var t = x(
      this._fragmentFiber
    );
    if (t === null) return Node.DOCUMENT_POSITION_DISCONNECTED;
    var l = [];
    p(
      this._fragmentFiber.child,
      !1,
      Wu,
      l,
      void 0,
      void 0
    );
    var a = z(t);
    if (l.length === 0) {
      if (l = a, S(this._fragmentFiber)) {
        e: {
          for (t = this._fragmentFiber.return; t !== null; ) {
            if (t.tag === 4) {
              t = t.stateNode.containerInfo;
              break e;
            }
            if (t.tag === 3 || t.tag === 5 || t.tag === 27)
              break;
            t = t.return;
          }
          t = null;
        }
        t != null && (l = t);
      }
      t = this._fragmentFiber;
      var n = a = l.compareDocumentPosition(e);
      return l === e ? n = Node.DOCUMENT_POSITION_CONTAINS : a & Node.DOCUMENT_POSITION_CONTAINED_BY && (l = E(t)[1], l === null ? n = Node.DOCUMENT_POSITION_PRECEDING : (e = z(l).compareDocumentPosition(
        e
      ), n = e === 0 || e & Node.DOCUMENT_POSITION_FOLLOWING ? Node.DOCUMENT_POSITION_FOLLOWING : Node.DOCUMENT_POSITION_PRECEDING)), n |= Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC;
    }
    t = z(l[0]), n = z(l[l.length - 1]);
    var i = S(this._fragmentFiber) ? t.parentElement : a;
    if (i == null)
      return Node.DOCUMENT_POSITION_DISCONNECTED;
    a = i.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_CONTAINED_BY, i = i.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_CONTAINED_BY;
    var d = t.compareDocumentPosition(e), b = n.compareDocumentPosition(e), M = d & Node.DOCUMENT_POSITION_CONTAINED_BY || b & Node.DOCUMENT_POSITION_CONTAINED_BY;
    return b = a && i && d & Node.DOCUMENT_POSITION_FOLLOWING && b & Node.DOCUMENT_POSITION_PRECEDING, t = a && t === e || i && n === e || M || b ? Node.DOCUMENT_POSITION_CONTAINED_BY : !a && t === e || !i && n === e ? Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC : d, t & Node.DOCUMENT_POSITION_DISCONNECTED || t & Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC || jy(
      t,
      this._fragmentFiber,
      l[0],
      l[l.length - 1],
      e
    ) ? t : Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC;
  };
  function jy(e, t, l, a, n) {
    var i = Ra(n);
    if (e & Node.DOCUMENT_POSITION_CONTAINED_BY) {
      if (l = !!i)
        e: {
          for (; i !== null; ) {
            if (i.tag === 7 && (i === t || i.alternate === t)) {
              l = !0;
              break e;
            }
            i = i.return;
          }
          l = !1;
        }
      return l;
    }
    if (e & Node.DOCUMENT_POSITION_CONTAINS) {
      if (i === null)
        return i = n.ownerDocument, n === i || n === i.documentElement || n === i.body;
      e: {
        for (i = t, t = x(t); i !== null; ) {
          if (!(i.tag !== 5 && i.tag !== 3 && i.tag !== 27 || i !== t && i.alternate !== t)) {
            i = !0;
            break e;
          }
          i = i.return;
        }
        i = !1;
      }
      return i;
    }
    return e & Node.DOCUMENT_POSITION_PRECEDING ? ((t = !!i) && !(t = i === l) && (t = C(
      l,
      i,
      U
    ), t === null ? t = !1 : (p(
      t,
      !0,
      $,
      i,
      l
    ), i = L, L = null, t = i !== null)), t) : e & Node.DOCUMENT_POSITION_FOLLOWING ? ((t = !!i) && !(t = i === a) && (t = C(
      a,
      i,
      U
    ), t === null ? t = !1 : (p(
      t,
      !0,
      O,
      i,
      a
    ), i = L, V = L = null, t = i !== null)), t) : !1;
  }
  function rp(e, t) {
    var l = e.ownerDocument.createRange();
    l.selectNodeContents(e), e = l.getBoundingClientRect(), window.scrollTo(
      window.scrollX + e.left,
      t ? window.scrollY + e.top : window.scrollY + e.bottom - window.innerHeight
    );
  }
  Kt.prototype.scrollIntoView = function(e) {
    if (typeof e == "object") throw Error(c(566));
    var t = [];
    p(
      this._fragmentFiber.child,
      !1,
      Wu,
      t,
      void 0,
      void 0
    );
    var l = e !== !1;
    if (t.length === 0) {
      var a = E(
        this._fragmentFiber
      );
      if (a = l ? a[1] || a[0] || x(this._fragmentFiber) : a[0] || a[1], a === null) return;
      if (a.tag === 6) {
        e = z(a), rp(e, l);
        return;
      }
      if (a = z(a), a.nodeType !== 9) {
        if (a.nodeType === 11) {
          l = "host" in a ? a.host : null, l !== null && l.scrollIntoView(e);
          return;
        }
        a.scrollIntoView(e);
      }
    }
    for (a = l ? t.length - 1 : 0; a !== (l ? -1 : t.length); ) {
      var n = t[a];
      n.tag === 6 ? (n = z(n), rp(n, l)) : z(n).scrollIntoView(e), a += l ? -1 : 1;
    }
  };
  function Oy(e, t) {
    return e = z(e), op(e, t), !1;
  }
  function op(e, t) {
    e.reactFragments == null && (e.reactFragments = /* @__PURE__ */ new Set()), e.reactFragments.add(t);
  }
  function sp(e, t) {
    var l = t._eventListeners;
    if (l !== null)
      for (var a = 0; a < l.length; a++) {
        var n = l[a];
        e.addEventListener(
          n.type,
          n.attachedListener,
          Vn(n.optionsOrUseCapture)
        );
      }
    e.nodeType !== 3 && (l = t._observers, l !== null && l.forEach(function(i) {
      for (var d = 0, b = 0; b < fl.length; b++) {
        var M = fl[b];
        (M.fragmentInstance !== t || M.observer !== i || M.instance !== e) && (fl[d++] = M);
      }
      fl.length = d, i.observe(e);
    }), op(e, t));
  }
  function Dy(e, t) {
    var l = t._eventListeners;
    if (l !== null)
      for (var a = 0; a < l.length; a++) {
        var n = l[a];
        e.removeEventListener(
          n.type,
          n.attachedListener,
          Vn(n.optionsOrUseCapture)
        );
      }
    e.nodeType !== 3 && (l = t._observers, l !== null && l.forEach(function(i) {
      typeof i.rootMargin == "string" ? Ry(
        t,
        i,
        e
      ) : i.unobserve(e);
    }), e.reactFragments != null && e.reactFragments.delete(t));
  }
  function Pu(e) {
    var t = e.firstChild;
    for (t && t.nodeType === 10 && (t = t.nextSibling); t; ) {
      var l = t;
      switch (t = t.nextSibling, l.nodeName) {
        case "HTML":
        case "HEAD":
        case "BODY":
          Pu(l), Dr(l);
          continue;
        case "SCRIPT":
        case "STYLE":
          continue;
        case "LINK":
          if (l.rel.toLowerCase() === "stylesheet") continue;
      }
      e.removeChild(l);
    }
  }
  function Uy(e, t, l, a) {
    for (; e.nodeType === 1; ) {
      var n = l;
      if (e.nodeName.toLowerCase() !== t.toLowerCase()) {
        if (!a && (e.nodeName !== "INPUT" || e.type !== "hidden"))
          break;
      } else if (a) {
        if (!e[gi])
          switch (t) {
            case "meta":
              if (!e.hasAttribute("itemprop")) break;
              return e;
            case "link":
              if (i = e.getAttribute("rel"), i === "stylesheet" && e.hasAttribute("data-precedence"))
                break;
              if (i !== n.rel || e.getAttribute("href") !== (n.href == null || n.href === "" ? null : n.href) || e.getAttribute("crossorigin") !== (n.crossOrigin == null ? null : n.crossOrigin) || e.getAttribute("title") !== (n.title == null ? null : n.title))
                break;
              return e;
            case "style":
              if (e.hasAttribute("data-precedence")) break;
              return e;
            case "script":
              if (i = e.getAttribute("src"), (i !== (n.src == null ? null : n.src) || e.getAttribute("type") !== (n.type == null ? null : n.type) || e.getAttribute("crossorigin") !== (n.crossOrigin == null ? null : n.crossOrigin)) && i && e.hasAttribute("async") && !e.hasAttribute("itemprop"))
                break;
              return e;
            default:
              return e;
          }
      } else if (t === "input" && e.type === "hidden") {
        var i = n.name == null ? null : "" + n.name;
        if (n.type === "hidden" && e.getAttribute("name") === i)
          return e;
      } else return e;
      if (e = nl(e.nextSibling), e === null) break;
    }
    return null;
  }
  function Hy(e, t, l) {
    if (t === "") return null;
    for (; e.nodeType !== 3; )
      if ((e.nodeType !== 1 || e.nodeName !== "INPUT" || e.type !== "hidden") && !l || (e = nl(e.nextSibling), e === null)) return null;
    return e;
  }
  function cp(e, t) {
    for (; e.nodeType !== 8; )
      if ((e.nodeType !== 1 || e.nodeName !== "INPUT" || e.type !== "hidden") && !t || (e = nl(e.nextSibling), e === null)) return null;
    return e;
  }
  function ed(e) {
    return e.data === "$?" || e.data === "$~";
  }
  function td(e) {
    return e.data === "$!" || e.data === "$?" && e.ownerDocument.readyState !== "loading";
  }
  function Ly(e, t) {
    var l = e.ownerDocument;
    if (e.data === "$~") e._reactRetry = t;
    else if (e.data !== "$?" || l.readyState !== "loading")
      t();
    else {
      var a = function() {
        t(), l.removeEventListener("DOMContentLoaded", a);
      };
      l.addEventListener("DOMContentLoaded", a), e._reactRetry = a;
    }
  }
  function nl(e) {
    for (; e != null; e = e.nextSibling) {
      var t = e.nodeType;
      if (t === 1 || t === 3) break;
      if (t === 8) {
        if (t = e.data, t === "$" || t === "$!" || t === "$?" || t === "$~" || t === "&" || t === "F!" || t === "F")
          break;
        if (t === "/$" || t === "/&") return null;
      }
    }
    return e;
  }
  var ld = null;
  function up(e) {
    e = e.nextSibling;
    for (var t = 0; e; ) {
      if (e.nodeType === 8) {
        var l = e.data;
        if (l === "/$" || l === "/&") {
          if (t === 0)
            return nl(e.nextSibling);
          t--;
        } else
          l !== "$" && l !== "$!" && l !== "$?" && l !== "$~" && l !== "&" || t++;
      }
      e = e.nextSibling;
    }
    return null;
  }
  function dp(e) {
    e = e.previousSibling;
    for (var t = 0; e; ) {
      if (e.nodeType === 8) {
        var l = e.data;
        if (l === "$" || l === "$!" || l === "$?" || l === "$~" || l === "&") {
          if (t === 0) return e;
          t--;
        } else l !== "/$" && l !== "/&" || t++;
      }
      e = e.previousSibling;
    }
    return null;
  }
  function By(e, t) {
    function l() {
      a = !0;
    }
    if (e.ownerDocument.activeElement === e) return !0;
    var a = !1;
    try {
      e.ownerDocument.addEventListener("focus", l, !0), (e.focus || HTMLElement.prototype.focus).call(e, t);
    } finally {
      e.ownerDocument.removeEventListener("focus", l, !0);
    }
    return a;
  }
  function ky(e) {
    W0(function() {
      W0(function(t) {
        return e(t);
      });
    });
  }
  function fp(e, t, l) {
    switch (t = Ji(l), e) {
      case "html":
        if (e = t.documentElement, !e) throw Error(c(452));
        return e;
      case "head":
        if (e = t.head, !e) throw Error(c(453));
        return e;
      case "body":
        if (e = t.body, !e) throw Error(c(454));
        return e;
      default:
        throw Error(c(451));
    }
  }
  function gp(e, t, l) {
    for (var a in l) {
      var n = l[a];
      l.hasOwnProperty(a) && n != null && $e(e, t, a, null, hy, n);
    }
    l.dangerouslySetInnerHTML != null && (e.textContent = ""), e.onclick === ml && (e.onclick = null), Dr(e);
  }
  function ad(e) {
    for (var t = e.attributes; t.length; )
      e.removeAttributeNode(t[0]);
    Dr(e);
  }
  var il = /* @__PURE__ */ new Map(), hp = /* @__PURE__ */ new Set();
  function Fi(e) {
    if (typeof e.getRootNode == "function") {
      var t = e.getRootNode();
      if (t.nodeType === 9 || t.nodeType === 11) return t;
    }
    return e.nodeType === 9 ? e : e.ownerDocument;
  }
  var Ql = ce.d;
  ce.d = {
    f: qy,
    r: Gy,
    D: Yy,
    C: Xy,
    L: Vy,
    m: $y,
    X: Zy,
    S: Qy,
    M: Ky
  };
  function qy() {
    var e = Ql.f(), t = Bo();
    return e || t;
  }
  function Gy(e) {
    var t = cn(e);
    t !== null && t.tag === 5 && t.type === "form" ? mh(t) : Ql.r(e);
  }
  var $n = typeof document > "u" ? null : document;
  function pp(e, t, l) {
    var a = $n;
    if (a && typeof t == "string" && t) {
      var n = Wt(t);
      n = 'link[rel="' + e + '"][href="' + n + '"]', typeof l == "string" && (n += '[crossorigin="' + l + '"]'), hp.has(n) || (hp.add(n), e = { rel: e, crossOrigin: l, href: t }, a.querySelector(n) === null && (t = a.createElement("link"), St(t, "link", e), ft(t), a.head.appendChild(t)));
    }
  }
  function Yy(e) {
    Ql.D(e), pp("dns-prefetch", e, null);
  }
  function Xy(e, t) {
    Ql.C(e, t), pp("preconnect", e, t);
  }
  function Vy(e, t, l) {
    Ql.L(e, t, l);
    var a = $n;
    if (a && e && t) {
      var n = 'link[rel="preload"][as="' + Wt(t) + '"]';
      t === "image" && l && l.imageSrcSet ? (n += '[imagesrcset="' + Wt(
        l.imageSrcSet
      ) + '"]', typeof l.imageSizes == "string" && (n += '[imagesizes="' + Wt(
        l.imageSizes
      ) + '"]')) : n += '[href="' + Wt(e) + '"]';
      var i = n;
      switch (t) {
        case "style":
          i = Qn(e);
          break;
        case "script":
          i = Zn(e);
      }
      if (!(il.has(i) || (e = _(
        {
          rel: "preload",
          href: t === "image" && l && l.imageSrcSet ? void 0 : e,
          as: t
        },
        l
      ), il.set(i, e), a.querySelector(n) !== null || t === "style" && a.querySelector(Wi(i)) || t === "script" && a.querySelector(Ii(i))))) {
        var d = a.createElement("link");
        St(d, "link", e), t === "style" && (d[Or] = !0, d.onload = d.onerror = function() {
          Nf(d);
        }), ft(d), a.head.appendChild(d);
      }
    }
  }
  function $y(e, t) {
    Ql.m(e, t);
    var l = $n;
    if (l && e) {
      var a = t && typeof t.as == "string" ? t.as : "script", n = 'link[rel="modulepreload"][as="' + Wt(a) + '"][href="' + Wt(e) + '"]', i = n;
      switch (a) {
        case "audioworklet":
        case "paintworklet":
        case "serviceworker":
        case "sharedworker":
        case "worker":
        case "script":
          i = Zn(e);
      }
      if (!il.has(i) && (e = _({ rel: "modulepreload", href: e }, t), il.set(i, e), l.querySelector(n) === null)) {
        switch (a) {
          case "audioworklet":
          case "paintworklet":
          case "serviceworker":
          case "sharedworker":
          case "worker":
          case "script":
            if (l.querySelector(Ii(i)))
              return;
        }
        a = l.createElement("link"), St(a, "link", e), ft(a), l.head.appendChild(a);
      }
    }
  }
  function Qy(e, t, l) {
    Ql.S(e, t, l);
    var a = $n;
    if (a && e) {
      var n = un(a).hoistableStyles, i = Qn(e);
      t = t || "default";
      var d = n.get(i);
      if (!d) {
        var b = { loading: 0, preload: null };
        if (d = a.querySelector(
          Wi(i)
        ))
          b.loading = 5;
        else {
          e = _(
            { rel: "stylesheet", href: e, "data-precedence": t },
            l
          ), (l = il.get(i)) && nd(e, l);
          var M = d = a.createElement("link");
          ft(M), St(M, "link", e), M._p = new Promise(function(k, Q) {
            M.onload = k, M.onerror = Q;
          }), M.addEventListener("load", function() {
            b.loading |= 1;
          }), M.addEventListener("error", function() {
            b.loading |= 2;
          }), b.loading |= 4, $o(d, t, a);
        }
        d = {
          type: "stylesheet",
          instance: d,
          count: 1,
          state: b
        }, n.set(i, d);
      }
    }
  }
  function Zy(e, t) {
    Ql.X(e, t);
    var l = $n;
    if (l && e) {
      var a = un(l).hoistableScripts, n = Zn(e), i = a.get(n);
      i || (i = l.querySelector(Ii(n)), i || (e = _({ src: e, async: !0 }, t), (t = il.get(n)) && id(e, t), i = l.createElement("script"), ft(i), St(i, "link", e), l.head.appendChild(i)), i = {
        type: "script",
        instance: i,
        count: 1,
        state: null
      }, a.set(n, i));
    }
  }
  function Ky(e, t) {
    Ql.M(e, t);
    var l = $n;
    if (l && e) {
      var a = un(l).hoistableScripts, n = Zn(e), i = a.get(n);
      i || (i = l.querySelector(Ii(n)), i || (e = _({ src: e, async: !0, type: "module" }, t), (t = il.get(n)) && id(e, t), i = l.createElement("script"), ft(i), St(i, "link", e), l.head.appendChild(i)), i = {
        type: "script",
        instance: i,
        count: 1,
        state: null
      }, a.set(n, i));
    }
  }
  function mp(e, t, l, a) {
    var n = (n = _e.current) ? Fi(n) : null;
    if (!n) throw Error(c(446));
    switch (e) {
      case "meta":
      case "title":
        return null;
      case "style":
        return typeof l.precedence == "string" && typeof l.href == "string" ? (l = Qn(l.href), t = un(
          n
        ).hoistableStyles, a = t.get(l), a || (a = {
          type: "style",
          instance: null,
          count: 0,
          state: null
        }, t.set(l, a)), a) : { type: "void", instance: null, count: 0, state: null };
      case "link":
        if (l.rel === "stylesheet" && typeof l.href == "string" && typeof l.precedence == "string") {
          e = Qn(l.href);
          var i = un(
            n
          ).hoistableStyles, d = i.get(e);
          if (d || (n = n.ownerDocument || n, d = {
            type: "stylesheet",
            instance: null,
            count: 0,
            state: { loading: 0, preload: null }
          }, i.set(e, d), (i = n.querySelector(
            Wi(e)
          )) ? i._p || (d.instance = i, d.state.loading = 5) : (i = il.get(e), i || (i = {
            rel: "preload",
            as: "style",
            href: l.href,
            crossOrigin: l.crossOrigin,
            integrity: l.integrity,
            media: l.media,
            hrefLang: l.hrefLang,
            referrerPolicy: l.referrerPolicy
          }, il.set(e, i)), Jy(
            n,
            e,
            i,
            d.state
          ))), t && a === null)
            throw Error(c(528, ""));
          return d;
        }
        if (t && a !== null)
          throw Error(c(529, ""));
        return null;
      case "script":
        return t = l.async, l = l.src, typeof l == "string" && t && typeof t != "function" && typeof t != "symbol" ? (l = Zn(l), t = un(
          n
        ).hoistableScripts, a = t.get(l), a || (a = {
          type: "script",
          instance: null,
          count: 0,
          state: null
        }, t.set(l, a)), a) : { type: "void", instance: null, count: 0, state: null };
      default:
        throw Error(c(444, e));
    }
  }
  function Qn(e) {
    return 'href="' + Wt(e) + '"';
  }
  function Wi(e) {
    return 'link[rel="stylesheet"][' + e + "]";
  }
  function vp(e) {
    return _({}, e, {
      "data-precedence": e.precedence,
      precedence: null
    });
  }
  function Jy(e, t, l, a) {
    if (t = e.querySelector(
      'link[rel="preload"][as="style"][' + t + "]"
    )) {
      if (t[Or] !== !0) {
        a.loading = 1;
        return;
      }
    } else
      t = e.createElement("link"), t[Or] = !0, t.onload = t.onerror = Nf.bind(null, t), St(t, "link", l), ft(t), e.head.appendChild(t);
    a.preload = t, t.addEventListener("load", function() {
      return a.loading |= 1;
    }), t.addEventListener("error", function() {
      return a.loading |= 2;
    });
  }
  function Zn(e) {
    return '[src="' + Wt(e) + '"]';
  }
  function Ii(e) {
    return "script[async]" + e;
  }
  function bp(e, t, l) {
    if (t.count++, t.instance === null)
      switch (t.type) {
        case "style":
          var a = e.querySelector(
            'style[data-href~="' + Wt(l.href) + '"]'
          );
          if (a)
            return t.instance = a, ft(a), a;
          var n = _({}, l, {
            "data-href": l.href,
            "data-precedence": l.precedence,
            href: null,
            precedence: null
          });
          return a = (e.ownerDocument || e).createElement(
            "style"
          ), ft(a), St(a, "style", n), $o(a, l.precedence, e), t.instance = a;
        case "stylesheet":
          n = Qn(l.href);
          var i = e.querySelector(
            Wi(n)
          );
          if (i)
            return t.state.loading |= 4, t.instance = i, ft(i), i;
          a = vp(l), (n = il.get(n)) && nd(a, n), i = (e.ownerDocument || e).createElement("link"), ft(i);
          var d = i;
          return d._p = new Promise(function(b, M) {
            d.onload = b, d.onerror = M;
          }), St(i, "link", a), t.state.loading |= 4, $o(i, l.precedence, e), t.instance = i;
        case "script":
          return i = Zn(l.src), (n = e.querySelector(
            Ii(i)
          )) ? (t.instance = n, ft(n), n) : (a = l, (n = il.get(i)) && (a = _({}, l), id(a, n)), e = e.ownerDocument || e, n = e.createElement("script"), ft(n), St(n, "link", a), e.head.appendChild(n), t.instance = n);
        case "void":
          return null;
        default:
          throw Error(c(443, t.type));
      }
    else
      t.type === "stylesheet" && (t.state.loading & 4) === 0 && (a = t.instance, t.state.loading |= 4, $o(a, l.precedence, e));
    return t.instance;
  }
  function $o(e, t, l) {
    for (var a = l.querySelectorAll(
      'link[rel="stylesheet"][data-precedence],style[data-precedence]'
    ), n = a.length ? a[a.length - 1] : null, i = n, d = 0; d < a.length; d++) {
      var b = a[d];
      if (b.dataset.precedence === t) i = b;
      else if (i !== n) break;
    }
    i ? i.parentNode.insertBefore(e, i.nextSibling) : (t = l.nodeType === 9 ? l.head : l, t.insertBefore(e, t.firstChild));
  }
  function nd(e, t) {
    e.crossOrigin == null && (e.crossOrigin = t.crossOrigin), e.referrerPolicy == null && (e.referrerPolicy = t.referrerPolicy), e.title == null && (e.title = t.title);
  }
  function id(e, t) {
    e.crossOrigin == null && (e.crossOrigin = t.crossOrigin), e.referrerPolicy == null && (e.referrerPolicy = t.referrerPolicy), e.integrity == null && (e.integrity = t.integrity);
  }
  var Qo = null;
  function yp(e, t, l) {
    if (Qo === null) {
      var a = /* @__PURE__ */ new Map(), n = Qo = /* @__PURE__ */ new Map();
      n.set(l, a);
    } else
      n = Qo, a = n.get(l), a || (a = /* @__PURE__ */ new Map(), n.set(l, a));
    if (a.has(e)) return a;
    for (a.set(e, null), l = l.getElementsByTagName(e), n = 0; n < l.length; n++) {
      var i = l[n];
      if (!(i[gi] || i[vt] || e === "link" && i.getAttribute("rel") === "stylesheet") && i.namespaceURI !== "http://www.w3.org/2000/svg") {
        var d = i.getAttribute(t) || "";
        d = e + d;
        var b = a.get(d);
        b ? b.push(i) : a.set(d, [i]);
      }
    }
    return a;
  }
  function rd(e, t, l) {
    e = e.ownerDocument || e, e.head.insertBefore(
      l,
      t === "title" ? e.querySelector("head > title") : null
    );
  }
  function Fy(e, t, l) {
    if (l === 1 || t.itemProp != null) return !1;
    switch (e) {
      case "meta":
      case "title":
        return !0;
      case "style":
        if (typeof t.precedence != "string" || typeof t.href != "string" || t.href === "")
          break;
        return !0;
      case "link":
        if (typeof t.rel != "string" || typeof t.href != "string" || t.href === "" || t.onLoad || t.onError)
          break;
        return t.rel === "stylesheet" ? (e = t.disabled, typeof t.precedence == "string" && e == null) : !0;
      case "script":
        if (t.async && typeof t.async != "function" && typeof t.async != "symbol" && !t.onLoad && !t.onError && t.src && typeof t.src == "string")
          return !0;
    }
    return !1;
  }
  function xp(e, t) {
    return e === "img" && t.src != null && t.src !== "" && t.onLoad == null && t.loading !== "lazy";
  }
  function wp(e) {
    return !(e.type === "stylesheet" && (e.state.loading & 3) === 0);
  }
  function Sp(e) {
    return (e.width || 100) * (e.height || 100) * (typeof devicePixelRatio == "number" ? devicePixelRatio : 1) * 0.25;
  }
  function Ep(e, t) {
    typeof t.decode == "function" && (e.imgCount++, t.complete || (e.imgBytes += Sp(t), e.suspenseyImages.push(t)), e = Py.bind(e), t.decode().then(e, e));
  }
  function Wy(e, t, l, a) {
    if (l.type === "stylesheet" && (typeof a.media != "string" || matchMedia(a.media).matches !== !1) && (l.state.loading & 4) === 0) {
      if (l.instance === null) {
        var n = Qn(a.href), i = t.querySelector(
          Wi(n)
        );
        if (i) {
          t = i._p, t !== null && typeof t == "object" && typeof t.then == "function" && (e.count++, e = Pi.bind(e), t.then(e, e)), l.state.loading |= 4, l.instance = i, ft(i);
          return;
        }
        i = t.ownerDocument || t, a = vp(a), (n = il.get(n)) && nd(a, n), i = i.createElement("link"), ft(i);
        var d = i;
        d._p = new Promise(function(b, M) {
          d.onload = b, d.onerror = M;
        }), St(i, "link", a), l.instance = i;
      }
      e.stylesheets === null && (e.stylesheets = /* @__PURE__ */ new Map()), e.stylesheets.set(l, t), (t = l.state.preload) && (l.state.loading & 3) === 0 && (e.count++, l = Pi.bind(e), t.addEventListener("load", l), t.addEventListener("error", l));
    }
  }
  var Zo = 0;
  function Iy(e, t) {
    return e.stylesheets && e.count === 0 && Jo(e, e.stylesheets), 0 < e.count || 0 < e.imgCount ? function(l) {
      var a = setTimeout(function() {
        if (e.stylesheets && Jo(e, e.stylesheets), e.unsuspend) {
          var i = e.unsuspend;
          e.unsuspend = null, i();
        }
      }, 6e4 + t);
      0 < e.imgBytes && Zo === 0 && (Zo = 62500 * my());
      var n = setTimeout(
        function() {
          if (e.waitingForImages = !1, e.count === 0 && (e.stylesheets && Jo(e, e.stylesheets), e.unsuspend)) {
            var i = e.unsuspend;
            e.unsuspend = null, i();
          }
        },
        (e.imgBytes > Zo ? 50 : 800) + t
      );
      return e.unsuspend = l, function() {
        e.unsuspend = null, clearTimeout(a), clearTimeout(n);
      };
    } : null;
  }
  function Tp(e) {
    if (e.count === 0 && (e.imgCount === 0 || !e.waitingForImages)) {
      if (e.stylesheets) Jo(e, e.stylesheets);
      else if (e.unsuspend) {
        var t = e.unsuspend;
        e.unsuspend = null, t();
      }
    }
  }
  function Pi() {
    this.count--, Tp(this);
  }
  function Py() {
    this.imgCount--, Tp(this);
  }
  var Ko = null;
  function Jo(e, t) {
    e.stylesheets = null, e.unsuspend !== null && (e.count++, Ko = /* @__PURE__ */ new Map(), t.forEach(ex, e), Ko = null, Pi.call(e));
  }
  function ex(e, t) {
    if (!(t.state.loading & 4)) {
      var l = Ko.get(e);
      if (l) var a = l.get(null);
      else {
        l = /* @__PURE__ */ new Map(), Ko.set(e, l);
        for (var n = e.querySelectorAll(
          "link[data-precedence],style[data-precedence]"
        ), i = 0; i < n.length; i++) {
          var d = n[i];
          (d.nodeName === "LINK" || d.getAttribute("media") !== "not all") && (l.set(d.dataset.precedence, d), a = d);
        }
        a && l.set(null, a);
      }
      n = t.instance, d = n.getAttribute("data-precedence"), i = l.get(d) || a, i === a && l.set(null, n), l.set(d, n), this.count++, a = Pi.bind(this), n.addEventListener("load", a), n.addEventListener("error", a), i ? i.parentNode.insertBefore(n, i.nextSibling) : (e = e.nodeType === 9 ? e.head : e, e.insertBefore(n, e.firstChild)), t.state.loading |= 4;
    }
  }
  var Kn = {
    $$typeof: se,
    Provider: null,
    Consumer: null,
    _currentValue: xe,
    _currentValue2: xe,
    _threadCount: 0
  };
  function tx(e, t, l, a, n, i, d, b, M) {
    this.tag = 1, this.containerInfo = e, this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.next = this.pendingContext = this.context = this.cancelPendingCommit = null, this.callbackPriority = 0, this.expirationTimes = qs(-1), this.entangledLanes = this.shellSuspendCounter = this.errorRecoveryDisabledLanes = this.expiredLanes = this.warmLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = qs(0), this.hiddenUpdates = qs(null), this.identifierPrefix = a, this.onUncaughtError = n, this.onCaughtError = i, this.onRecoverableError = d, this.pooledCache = null, this.pooledCacheLanes = 0, this.formState = M, this.transitionTypes = null, this.incompleteTransitions = /* @__PURE__ */ new Map();
  }
  function _p(e, t, l, a, n, i, d, b, M, k, Q, te) {
    return e = new tx(
      e,
      t,
      l,
      d,
      M,
      k,
      Q,
      te,
      b
    ), t = 1, i === !0 && (t |= 24), i = Ct(3, null, null, t), e.current = i, i.stateNode = e, t = wc(), t.refCount++, e.pooledCache = t, t.refCount++, i.memoizedState = {
      element: a,
      isDehydrated: l,
      cache: t
    }, _c(i), e;
  }
  function Mp(e) {
    return e ? (e = xn, e) : xn;
  }
  function zp(e, t, l, a, n, i) {
    n = Mp(n), a.context === null ? a.context = n : a.pendingContext = n, a = na(t), a.payload = { element: l }, i = i === void 0 ? null : i, i !== null && (a.callback = i), l = ia(e, a, t), l !== null && (Ut(l, e, t), Ri(l, e, t));
  }
  function Np(e, t) {
    if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
      var l = e.retryLane;
      e.retryLane = l !== 0 && l < t ? l : t;
    }
  }
  function od(e, t) {
    Np(e, t), (e = e.alternate) && Np(e, t);
  }
  function Ap(e) {
    if (e.tag === 13 || e.tag === 31) {
      var t = Da(e, 67108864);
      t !== null && Ut(t, e, 67108864), od(e, 67108864);
    }
  }
  function Rp(e) {
    if (e.tag === 13 || e.tag === 31) {
      var t = Zt();
      t = Gs(t);
      var l = Da(e, t);
      l !== null && Ut(l, e, t), od(e, t);
    }
  }
  var Jn = !0;
  function lx(e, t, l, a) {
    var n = W.T;
    W.T = null;
    var i = ce.p;
    try {
      ce.p = 2, sd(e, t, l, a);
    } finally {
      ce.p = i, W.T = n;
    }
  }
  function ax(e, t, l, a) {
    var n = W.T;
    W.T = null;
    var i = ce.p;
    try {
      ce.p = 8, sd(e, t, l, a);
    } finally {
      ce.p = i, W.T = n;
    }
  }
  function sd(e, t, l, a) {
    if (Jn) {
      var n = cd(a);
      if (n === null)
        Xu(
          e,
          t,
          a,
          Fo,
          l
        ), jp(e, a);
      else if (ix(
        n,
        e,
        t,
        l,
        a
      ))
        a.stopPropagation();
      else if (jp(e, a), t & 4 && -1 < nx.indexOf(e)) {
        for (; n !== null; ) {
          var i = cn(n);
          if (i !== null)
            switch (i.tag) {
              case 3:
                if (i = i.stateNode, i.current.memoizedState.isDehydrated) {
                  var d = Aa(i.pendingLanes);
                  if (d !== 0) {
                    var b = i;
                    for (b.pendingLanes |= 2, b.entangledLanes |= 2; d; ) {
                      var M = 1 << 31 - qt(d);
                      b.entanglements[1] |= M, d &= ~M;
                    }
                    Ml(i), (Ge & 6) === 0 && (Uo = Bt() + 500, Qi(0));
                  }
                }
                break;
              case 31:
              case 13:
                b = Da(i, 2), b !== null && Ut(b, i, 2), Bo(), od(i, 2);
            }
          if (i = cd(a), i === null && Xu(
            e,
            t,
            a,
            Fo,
            l
          ), i === n) break;
          n = i;
        }
        n !== null && a.stopPropagation();
      } else
        Xu(
          e,
          t,
          a,
          null,
          l
        );
    }
  }
  function cd(e) {
    return e = Ks(e), ud(e);
  }
  var Fo = null;
  function ud(e) {
    if (Fo = null, e = Ra(e), e !== null) {
      var t = f(e);
      if (t === null) e = null;
      else {
        var l = t.tag;
        if (l === 13) {
          if (e = m(t), e !== null) return e;
          e = null;
        } else if (l === 31) {
          if (e = v(t), e !== null) return e;
          e = null;
        } else if (l === 3) {
          if (t.stateNode.current.memoizedState.isDehydrated)
            return t.tag === 3 ? t.stateNode.containerInfo : null;
          e = null;
        } else t !== e && (e = null);
      }
    }
    return Fo = e, null;
  }
  function Cp(e) {
    switch (e) {
      case "beforetoggle":
      case "cancel":
      case "click":
      case "close":
      case "contextmenu":
      case "copy":
      case "cut":
      case "auxclick":
      case "dblclick":
      case "dragend":
      case "dragstart":
      case "drop":
      case "focusin":
      case "focusout":
      case "input":
      case "invalid":
      case "keydown":
      case "keypress":
      case "keyup":
      case "mousedown":
      case "mouseup":
      case "paste":
      case "pause":
      case "play":
      case "pointercancel":
      case "pointerdown":
      case "pointerup":
      case "ratechange":
      case "reset":
      case "seeked":
      case "submit":
      case "toggle":
      case "touchcancel":
      case "touchend":
      case "touchstart":
      case "volumechange":
      case "change":
      case "selectionchange":
      case "textInput":
      case "compositionstart":
      case "compositionend":
      case "compositionupdate":
      case "beforeblur":
      case "afterblur":
      case "beforeinput":
      case "blur":
      case "fullscreenchange":
      case "fullscreenerror":
      case "focus":
      case "hashchange":
      case "popstate":
      case "select":
      case "selectstart":
        return 2;
      case "drag":
      case "dragenter":
      case "dragexit":
      case "dragleave":
      case "dragover":
      case "mousemove":
      case "mouseout":
      case "mouseover":
      case "pointermove":
      case "pointerout":
      case "pointerover":
      case "resize":
      case "scroll":
      case "touchmove":
      case "wheel":
      case "mouseenter":
      case "mouseleave":
      case "pointerenter":
      case "pointerleave":
        return 8;
      case "message":
        switch (mv()) {
          case mf:
            return 2;
          case vf:
            return 8;
          case Nr:
          case vv:
            return 32;
          case bf:
            return 268435456;
          default:
            return 32;
        }
      default:
        return 32;
    }
  }
  var dd = !1, va = null, ba = null, ya = null, er = /* @__PURE__ */ new Map(), tr = /* @__PURE__ */ new Map(), xa = [], nx = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset".split(
    " "
  );
  function jp(e, t) {
    switch (e) {
      case "focusin":
      case "focusout":
        va = null;
        break;
      case "dragenter":
      case "dragleave":
        ba = null;
        break;
      case "mouseover":
      case "mouseout":
        ya = null;
        break;
      case "pointerover":
      case "pointerout":
        er.delete(t.pointerId);
        break;
      case "gotpointercapture":
      case "lostpointercapture":
        tr.delete(t.pointerId);
    }
  }
  function lr(e, t, l, a, n, i) {
    return e === null || e.nativeEvent !== i ? (e = {
      blockedOn: t,
      domEventName: l,
      eventSystemFlags: a,
      nativeEvent: i,
      targetContainers: [n]
    }, t !== null && (t = cn(t), t !== null && Ap(t)), e) : (e.eventSystemFlags |= a, t = e.targetContainers, n !== null && t.indexOf(n) === -1 && t.push(n), e);
  }
  function ix(e, t, l, a, n) {
    switch (t) {
      case "focusin":
        return va = lr(
          va,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "dragenter":
        return ba = lr(
          ba,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "mouseover":
        return ya = lr(
          ya,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "pointerover":
        var i = n.pointerId;
        return er.set(
          i,
          lr(
            er.get(i) || null,
            e,
            t,
            l,
            a,
            n
          )
        ), !0;
      case "gotpointercapture":
        return i = n.pointerId, tr.set(
          i,
          lr(
            tr.get(i) || null,
            e,
            t,
            l,
            a,
            n
          )
        ), !0;
    }
    return !1;
  }
  function Op(e) {
    var t = Ra(e.target);
    if (t !== null) {
      var l = f(t);
      if (l !== null) {
        if (t = l.tag, t === 13) {
          if (t = m(l), t !== null) {
            e.blockedOn = t, _f(e.priority, function() {
              Rp(l);
            });
            return;
          }
        } else if (t === 31) {
          if (t = v(l), t !== null) {
            e.blockedOn = t, _f(e.priority, function() {
              Rp(l);
            });
            return;
          }
        } else if (t === 3 && l.stateNode.current.memoizedState.isDehydrated) {
          e.blockedOn = l.tag === 3 ? l.stateNode.containerInfo : null;
          return;
        }
      }
    }
    e.blockedOn = null;
  }
  function Wo(e) {
    if (e.blockedOn !== null) return !1;
    for (var t = e.targetContainers; 0 < t.length; ) {
      var l = cd(e.nativeEvent);
      if (l === null) {
        l = e.nativeEvent;
        var a = new l.constructor(
          l.type,
          l
        );
        Zs = a, l.target.dispatchEvent(a), Zs = null;
      } else
        return t = cn(l), t !== null && Ap(t), e.blockedOn = l, !1;
      t.shift();
    }
    return !0;
  }
  function Dp(e, t, l) {
    Wo(e) && l.delete(t);
  }
  function rx() {
    dd = !1, va !== null && Wo(va) && (va = null), ba !== null && Wo(ba) && (ba = null), ya !== null && Wo(ya) && (ya = null), er.forEach(Dp), tr.forEach(Dp);
  }
  function Io(e, t) {
    e.blockedOn === t && (e.blockedOn = null, dd || (dd = !0, r.unstable_scheduleCallback(
      r.unstable_NormalPriority,
      rx
    )));
  }
  var Po = null;
  function Up(e) {
    Po !== e && (Po = e, r.unstable_scheduleCallback(
      r.unstable_NormalPriority,
      function() {
        Po === e && (Po = null);
        for (var t = 0; t < e.length; t += 3) {
          var l = e[t], a = e[t + 1], n = e[t + 2];
          if (typeof a != "function") {
            if (ud(a || l) === null)
              continue;
            break;
          }
          var i = cn(l);
          i !== null && (e.splice(t, 3), t -= 3, Qc(
            i,
            {
              pending: !0,
              data: n,
              method: l.method,
              action: a
            },
            a,
            n
          ));
        }
      }
    ));
  }
  function Fn(e) {
    function t(M) {
      return Io(M, e);
    }
    va !== null && Io(va, e), ba !== null && Io(ba, e), ya !== null && Io(ya, e), er.forEach(t), tr.forEach(t);
    for (var l = 0; l < xa.length; l++) {
      var a = xa[l];
      a.blockedOn === e && (a.blockedOn = null);
    }
    for (; 0 < xa.length && (l = xa[0], l.blockedOn === null); )
      Op(l), l.blockedOn === null && xa.shift();
    if (l = (e.ownerDocument || e).$$reactFormReplay, l != null)
      for (a = 0; a < l.length; a += 3) {
        var n = l[a], i = l[a + 1], d = n[Rt] || null;
        if (typeof i == "function")
          d || Up(l);
        else if (d) {
          var b = null;
          if (i && i.hasAttribute("formAction")) {
            if (n = i, d = i[Rt] || null)
              b = d.formAction;
            else if (ud(n) !== null) continue;
          } else b = d.action;
          typeof b == "function" ? l[a + 1] = b : (l.splice(a, 3), a -= 3), Up(l);
        }
      }
  }
  function Hp() {
    function e(i) {
      i.canIntercept && i.info === "react-transition" && i.intercept({
        handler: function() {
          return new Promise(function(d) {
            return n = d;
          });
        },
        focusReset: "manual",
        scroll: "manual"
      });
    }
    function t() {
      n !== null && (n(), n = null), a || setTimeout(l, 20);
    }
    function l() {
      if (!a && !navigation.transition) {
        var i = navigation.currentEntry;
        i && i.url != null && navigation.navigate(i.url, {
          state: i.getState(),
          info: "react-transition",
          history: "replace"
        });
      }
    }
    if (typeof navigation == "object") {
      var a = !1, n = null;
      return navigation.addEventListener("navigate", e), navigation.addEventListener("navigatesuccess", t), navigation.addEventListener("navigateerror", t), setTimeout(l, 100), function() {
        a = !0, navigation.removeEventListener("navigate", e), navigation.removeEventListener("navigatesuccess", t), navigation.removeEventListener("navigateerror", t), n !== null && (n(), n = null);
      };
    }
  }
  function fd(e) {
    this._internalRoot = e;
  }
  es.prototype.render = fd.prototype.render = function(e) {
    var t = this._internalRoot;
    if (t === null) throw Error(c(409));
    var l = t.current, a = Zt();
    zp(l, a, e, t, null, null);
  }, es.prototype.unmount = fd.prototype.unmount = function() {
    var e = this._internalRoot;
    if (e !== null) {
      this._internalRoot = null;
      var t = e.containerInfo;
      zp(e.current, 2, null, e, null, null), Bo(), t[sn] = null;
    }
  };
  function es(e) {
    this._internalRoot = e;
  }
  es.prototype.unstable_scheduleHydration = function(e) {
    if (e) {
      var t = Tf();
      e = { blockedOn: null, target: e, priority: t };
      for (var l = 0; l < xa.length && t !== 0 && t < xa[l].priority; l++) ;
      xa.splice(l, 0, e), l === 0 && Op(e);
    }
  };
  var Lp = o.version;
  if (Lp !== "19.3.1")
    throw Error(
      c(
        527,
        Lp,
        "19.3.1"
      )
    );
  ce.findDOMNode = function(e) {
    var t = e._reactInternals;
    if (t === void 0)
      throw typeof e.render == "function" ? Error(c(188)) : (e = Object.keys(e).join(","), Error(c(268, e)));
    return e = y(t), e = e !== null ? w(e) : null, e = e === null ? null : e.stateNode, e;
  };
  var ox = {
    bundleType: 0,
    version: "19.3.1",
    rendererPackageName: "react-dom",
    currentDispatcherRef: W,
    reconcilerVersion: "19.3.1"
  };
  if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
    var ts = __REACT_DEVTOOLS_GLOBAL_HOOK__;
    if (!ts.isDisabled && ts.supportsFiber)
      try {
        ui = ts.inject(
          ox
        ), kt = ts;
      } catch {
      }
  }
  return nr.createRoot = function(e, t) {
    if (!u(e)) throw Error(c(299));
    var l = !1, a = "", n = Mh, i = zh, d = Nh;
    return t != null && (t.unstable_strictMode === !0 && (l = !0), t.identifierPrefix !== void 0 && (a = t.identifierPrefix), t.onUncaughtError !== void 0 && (n = t.onUncaughtError), t.onCaughtError !== void 0 && (i = t.onCaughtError), t.onRecoverableError !== void 0 && (d = t.onRecoverableError)), t = _p(
      e,
      1,
      !1,
      null,
      null,
      l,
      a,
      null,
      n,
      i,
      d,
      Hp
    ), e[sn] = t.current, Yu(e), new fd(t);
  }, nr.hydrateRoot = function(e, t, l) {
    if (!u(e)) throw Error(c(299));
    var a = !1, n = "", i = Mh, d = zh, b = Nh, M = null;
    return l != null && (l.unstable_strictMode === !0 && (a = !0), l.identifierPrefix !== void 0 && (n = l.identifierPrefix), l.onUncaughtError !== void 0 && (i = l.onUncaughtError), l.onCaughtError !== void 0 && (d = l.onCaughtError), l.onRecoverableError !== void 0 && (b = l.onRecoverableError), l.formState !== void 0 && (M = l.formState)), t = _p(
      e,
      1,
      !0,
      t,
      l ?? null,
      a,
      n,
      M,
      i,
      d,
      b,
      Hp
    ), t.context = Mp(null), l = t.current, a = Zt(), a = Gs(a), n = na(a), n.callback = null, ia(l, n, a), l = a, t.current.lanes = l, fi(t, l), Ml(t), e[sn] = t.current, Yu(e), new es(t);
  }, nr.version = "19.3.1", nr;
}
var Kp;
function bx() {
  if (Kp) return pd.exports;
  Kp = 1;
  function r() {
    if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(r);
      } catch (o) {
        console.error(o);
      }
  }
  return r(), pd.exports = vx(), pd.exports;
}
var yx = bx();
const xx = "#lg-console-root{position:fixed;inset:0;z-index:9000;font-family:-apple-system,BlinkMacSystemFont,SF Pro Text,Segoe UI,system-ui,sans-serif;color:var(--lg-foreground);background:#050810}#lg-console-root *,#lg-console-root *:before,#lg-console-root *:after{box-sizing:border-box}.lg-app{--lg-fill: #22d6b8;--lg-on: #22d6b8;--lg-off: rgb(255 255 255 / .16);--lg-destructive: #ff5d5d;--lg-corner-shape: squircle;position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#050810}.lg-aurora{position:fixed;inset:0;width:100%;height:100%;display:block;pointer-events:none}.lg-stage{position:relative;z-index:1;display:flex;flex-direction:column;height:100%;overflow:hidden}.lg-toolbar-wrap{padding:14px 16px 0}.lg-capsulebar{display:flex;align-items:center;gap:10px;padding:10px 18px 0;flex-wrap:wrap}.lg-spacer{flex:1 1 auto}.lg-capsule{display:flex;align-items:center;gap:4px 14px;flex-wrap:wrap;padding:9px 16px;font-size:12px;line-height:1}.lg-cap-item{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}.lg-cap-divider{width:1px;height:13px;background:#ffffff29;margin-inline-end:7px}.lg-dot{width:7px;height:7px;border-radius:50%;background:#ffffff73;box-shadow:0 0 8px #ffffff40;flex:none}.lg-dot.ok{background:#35e6a6;box-shadow:0 0 9px #35e6a6bf}.lg-dot.warn{background:#ffc65c;box-shadow:0 0 9px #ffc65cb3}.lg-dot.bad{background:#ff6b6b;box-shadow:0 0 9px #ff6b6bb3}.lg-body{flex:1 1 auto;overflow:auto;padding:16px 18px 32px;scrollbar-width:thin}.lg-view{max-width:1280px;margin:0 auto;display:flex;flex-direction:column;gap:16px}.lg-view-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:4px 4px 0}.lg-view-head h1{margin:0;font-size:22px;font-weight:650;letter-spacing:.01em}.lg-view-sub{margin:6px 0 0;font-size:12.5px;max-width:78ch;color:#ffffff9e;line-height:1.5}.lg-head-actions{display:flex;align-items:center;gap:12px}.lg-grid{display:grid;gap:16px}.lg-grid.bots{grid-template-columns:repeat(auto-fill,minmax(320px,1fr))}.lg-grid.two{grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}.lg-grid.orch{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}.lg-col{display:flex;flex-direction:column;gap:16px;min-width:0}@media(max-width:1040px){.lg-grid.orch{grid-template-columns:minmax(0,1fr)}}.lg-card{padding:18px;display:flex;flex-direction:column;gap:12px;min-width:0;color:var(--lg-foreground)}.lg-card-head{display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px}.lg-card-head h2{margin:0;font-size:15px;font-weight:600;letter-spacing:.01em}.lg-card-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end;flex-shrink:0}.lg-card-actions button,.lg-toolbar-wrap button{white-space:nowrap}.lg-card-foot{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding-top:2px}.lg-sub{margin-top:4px;font-size:12px;color:#ffffff94;line-height:1.45}.lg-chips{display:flex;flex-wrap:wrap;gap:7px;align-items:center}.lg-chip{display:inline-flex;align-items:center;gap:5px;max-width:100%;padding:3px 9px;border-radius:999px;border:1px solid rgb(255 255 255 / .12);background:#ffffff0f;color:#ffffffdb;font-size:11.5px;line-height:1.5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lg-chip.ok{color:#8ff2cd;border-color:#40e6b05c;background:#20b48429}.lg-chip.warn{color:#ffd489;border-color:#ffc65c57;background:#be821e29}.lg-chip.bad{color:#faa;border-color:#ff6b6b5c;background:#be3c3c2e}.lg-chip.info{color:#a9c6ff;border-color:#789eff57;background:#506edc29}.lg-kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:12px;margin:0}.lg-kv div{display:flex;flex-direction:column;gap:3px;min-width:0}.lg-kv dt{font-size:10px;text-transform:uppercase;letter-spacing:.09em;color:#ffffff7a}.lg-kv dd{margin:0;font-size:13.5px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;direction:ltr;unicode-bidi:isolate}.lg-list{display:flex;flex-direction:column}.lg-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 0;border-top:1px solid rgb(255 255 255 / .07)}.lg-row:first-child{border-top:0}.lg-row-main{display:flex;flex-direction:column;gap:5px;min-width:0}.lg-row-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:13px}.lg-row-controls{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}.lg-toggle{display:inline-flex;align-items:center;gap:7px;font-size:11.5px;color:#ffffffb8;white-space:nowrap}.lg-arrow{color:#ffffff73}.lg-form{display:flex;align-items:flex-end;gap:10px;flex-wrap:wrap}.lg-form>.lg-grow{flex:1 1 180px;min-width:150px}.lg-field-label{font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:#ffffff80;margin-bottom:5px}.lg-stack{display:flex;flex-direction:column;gap:10px}.lg-note,.lg-empty,.lg-footnote{font-size:12px;color:#ffffff8f;line-height:1.5;margin:0}.lg-empty{font-size:13px;padding:10px 0}.lg-error{font-size:12px;color:#ff9d9d;margin:0;overflow-wrap:anywhere}.lg-warn{font-size:12px;color:#ffd489;margin:0;line-height:1.5}.lg-mono{font-family:ui-monospace,SFMono-Regular,SF Mono,Menlo,Consolas,monospace;font-size:11.5px;letter-spacing:-.01em;direction:ltr;unicode-bidi:isolate}.lg-link{background:none;border:0;padding:0;color:#8fd8ff;cursor:pointer;font:inherit}.lg-link:hover{text-decoration:underline}.lg-live{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:#ffffffb8}.lg-scrollbox{max-height:280px;overflow:auto;scrollbar-width:thin;padding-inline-end:4px}.lg-scrollbox.tall{max-height:460px}.lg-feed-row{display:grid;grid-template-columns:132px 132px minmax(0,1fr);gap:4px 12px;padding:7px 0;border-top:1px solid rgb(255 255 255 / .06);font-size:12px;align-items:baseline}.lg-feed-row:first-child{border-top:0}.lg-feed-time{color:#ffffff80;white-space:nowrap}.lg-feed-action{color:#9fe7ff;font-weight:550;overflow-wrap:anywhere}.lg-feed-row .lg-note,.lg-feed-row .lg-mono{overflow-wrap:anywhere}.lg-json{margin:0;max-height:420px;overflow:auto;padding:12px;border-radius:14px;background:#00000059;border:1px solid rgb(255 255 255 / .08);font-family:ui-monospace,SFMono-Regular,SF Mono,Menlo,Consolas,monospace;font-size:11.5px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}.lg-toast{position:fixed;left:50%;bottom:26px;transform:translate(-50%);max-width:min(560px,86vw);padding:10px 18px;font-size:12.5px;z-index:10000}.lg-toast.bad{color:#ffb3b3}@media(max-width:720px){.lg-body{padding:12px 12px 28px}.lg-toolbar-wrap{padding:10px 10px 0}.lg-capsulebar{padding:8px 12px 0}.lg-feed-row{grid-template-columns:minmax(0,1fr)}.lg-row{align-items:flex-start;flex-direction:column}.lg-row-controls{justify-content:flex-start}}@media(prefers-reduced-motion:reduce){.lg-app *{scroll-behavior:auto}}";
var wx = Lm();
const Jp = "glisse-styles";
function Sx(r) {
  if (typeof document > "u" || document.getElementById(Jp)) return;
  const o = document.createElement("style");
  o.id = Jp, o.textContent = r, document.head.prepend(o);
}
var Ex = `:where(:root,[data-theme=light]){--lg-foreground:#000000e0;--lg-muted:#3c3c4399;--lg-glass:#fff9;--lg-sidebar-glass:#e3e2e199;--lg-glass-active:#ececf0d9;--lg-glass-clear:#ffffff24;--lg-glass-clear-active:#ffffff47;--lg-edge:#00000014;--lg-drop:#0000000f;--lg-selection:#0000001a;--lg-tab-selection:var(--lg-selection);--lg-tab-well:transparent;--lg-tab-vivid:#000 8%;--lg-lens:#00000008;--lg-lens-drop:#0000001c;--lg-segment-track:#7676801f;--lg-segment-thumb:#fff;--lg-segment-label:#000;--lg-segment-lens:#00000008;--lg-surface:#fafafcdb;--lg-surface-edge:#00000014;--lg-shadow:#1919231f;--lg-highlight:#3c3c4317;--lg-hover:#0000000d;--lg-separator:#3c3c4326;--lg-destructive:#ff383c;--lg-track:#3b3b424d;--lg-rail:#0000001a;--lg-within:#0000000f;--lg-within-active:#0000001c;--lg-dialog-action:#0000001a;--lg-dialog-action-active:#0000002b;--lg-on:#34c759;--lg-fill:#08f;--lg-ring:#0006;--lg-lens-shine:-1.5;--lg-rim-shine:.3;--lg-ease:cubic-bezier(.25, .1, .25, 1);--lg-field-glass:#fcfcfc80;--lg-field-glass-active:#ececf0cc;--lg-field-saturate:1.95;--lg-field-gain:1;--lg-field-shine:.5;--lg-field-outline:#0000000f;--lg-field-shade:#00000012;--lg-field-inner:#00000005;--lg-placeholder:#00000080;--lg-input-clear:#00000080;--lg-vibrant:gray;--lg-vibrant-blend:difference;--lg-vibrant-icon:.75}@supports (mix-blend-mode:plus-darker){:where(:root,[data-theme=light]){--lg-vibrant-blend:plus-darker}}:where([data-theme=dark]){--lg-foreground:#fff;--lg-field-glass:#6e6e6e59;--lg-field-glass-active:#96969666;--lg-field-saturate:1.7;--lg-field-gain:1.1;--lg-field-shine:.27;--lg-field-outline:#0003;--lg-field-shade:#0003;--lg-field-inner:transparent;--lg-placeholder:#ffffffa8;--lg-input-clear:#ffffff8c;--lg-vibrant:#7c7c7c;--lg-vibrant-blend:plus-lighter;--lg-vibrant-icon:.65;--lg-muted:#ebebf599;--lg-glass:#2828289e;--lg-sidebar-glass:#1313139e;--lg-glass-active:#4646469e;--lg-glass-clear:#ffffff1f;--lg-glass-clear-active:#ffffff3d;--lg-edge:#ffffff14;--lg-drop:transparent;--lg-selection:#ffffff25;--lg-tab-selection:transparent;--lg-tab-well:#00000040;--lg-tab-vivid:#fff 18%;--lg-lens:#ffffff0e;--lg-lens-drop:transparent;--lg-segment-track:transparent;--lg-segment-thumb:#ebebf54d;--lg-segment-label:#fff;--lg-segment-lens:transparent;--lg-surface:#1c1c1fdb;--lg-surface-edge:#ffffff21;--lg-shadow:#00000061;--lg-highlight:#ebebf521;--lg-hover:#ffffff1a;--lg-separator:#ebebf529;--lg-destructive:#ff4245;--lg-track:#ebebf54d;--lg-rail:#ffffff1a;--lg-within:#ffffff17;--lg-within-active:#ffffff2b;--lg-dialog-action:#ffffff26;--lg-dialog-action-active:#ffffff3d;--lg-on:#30d158;--lg-fill:#0091ff;--lg-ring:#ffffff80;--lg-lens-shine:1;--lg-rim-shine:.13}@media (prefers-color-scheme:dark){:where(:root:not([data-theme=light])){--lg-foreground:#fff;--lg-field-glass:#6e6e6e59;--lg-field-glass-active:#96969666;--lg-field-saturate:1.7;--lg-field-gain:1.1;--lg-field-shine:.27;--lg-field-outline:#0003;--lg-field-shade:#0003;--lg-field-inner:transparent;--lg-placeholder:#ffffffa8;--lg-input-clear:#ffffff8c;--lg-vibrant:#7c7c7c;--lg-vibrant-blend:plus-lighter;--lg-vibrant-icon:.65;--lg-muted:#ebebf599;--lg-glass:#2828289e;--lg-sidebar-glass:#1313139e;--lg-glass-active:#4646469e;--lg-glass-clear:#ffffff1f;--lg-glass-clear-active:#ffffff3d;--lg-edge:#ffffff14;--lg-drop:transparent;--lg-selection:#ffffff25;--lg-tab-selection:transparent;--lg-tab-well:#00000040;--lg-tab-vivid:#fff 18%;--lg-lens:#ffffff0e;--lg-lens-drop:transparent;--lg-segment-track:transparent;--lg-segment-thumb:#ebebf54d;--lg-segment-label:#fff;--lg-segment-lens:transparent;--lg-surface:#1c1c1fdb;--lg-surface-edge:#ffffff21;--lg-shadow:#00000061;--lg-highlight:#ebebf521;--lg-hover:#ffffff1a;--lg-separator:#ebebf529;--lg-destructive:#ff4245;--lg-track:#ebebf54d;--lg-rail:#ffffff1a;--lg-within:#ffffff17;--lg-within-active:#ffffff2b;--lg-dialog-action:#ffffff26;--lg-dialog-action-active:#ffffff3d;--lg-on:#30d158;--lg-fill:#0091ff;--lg-ring:#ffffff80;--lg-lens-shine:1;--lg-rim-shine:.13}}:where([class^=lg-],[class*=\\ lg-],.lg-input-trailing kbd,.lg-radio input,.lg-stepper button,.lg-select select,.lg-spinner>span),:where([class^=lg-],[class*=\\ lg-]):before,:where([class^=lg-],[class*=\\ lg-]):after{corner-shape:var(--lg-corner-shape,round)}.lg-glass{background-color:var(--lg-glass);background-image:var(--lg-rim,none);--lg-finish:brightness(var(--lg-gain,1)) saturate(var(--lg-saturate,1.5));-webkit-backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 1px 3px var(--lg-drop);background-size:100% 100%;position:relative}.lg-glass[data-rim]{box-shadow:0 1px 3px var(--lg-drop)}.lg-glass[data-drawn]{isolation:isolate}.lg-glass[data-drawn=whole]{-webkit-backdrop-filter:none;backdrop-filter:none}.lg-drawn{z-index:-1;border-radius:inherit;pointer-events:none;position:absolute;inset:0;overflow:hidden}.lg-drawn>canvas{width:100%;height:100%;display:block;position:absolute;inset:0}.lg-drawn:after{content:"";background:var(--lg-rim,none) 0 0 / 100% 100%;position:absolute;inset:0}.lg-glass:after{content:"";border-radius:inherit;pointer-events:none;background:radial-gradient(circle 240px at var(--lg-x,50%) var(--lg-y,50%), #ffffff09, #ffffff06 50%, transparent);opacity:0;transition:opacity .22s ease-in-out;position:absolute;inset:0}.lg-glass[data-pressed]:after{opacity:1;transition-duration:0s}.lg-glass[data-variant=regular]{--lg-blur:16px}.lg-glass[data-variant=clear]{--lg-blur:.5px;background-color:var(--lg-glass-clear)}.lg-glass[data-tint]{background-color:color-mix(in srgb, var(--lg-tint) 86%, transparent)}.lg-glass[data-tint][data-variant=clear]{background-color:color-mix(in srgb, var(--lg-tint) 70%, transparent)}.lg-glass[data-interactive]{cursor:default;touch-action:manipulation;-webkit-tap-highlight-color:transparent;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;transition:background-color .2s}.lg-glass[data-interactive]:after{background:radial-gradient(circle 180px at var(--lg-x,50%) var(--lg-y,50%), #fff3, #ffffff12 55%, transparent)}.lg-glass[data-interactive][data-pressed]:not([data-tint]){background-color:var(--lg-glass-active);transition-duration:0s}.lg-glass[data-interactive][data-pressed][data-variant=clear]:not([data-tint]){background-color:var(--lg-glass-clear-active)}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=sm]{--lg-control-size:28px;--lg-control-pad:12px;--lg-control-font:13px}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=md]{--lg-control-size:32px;--lg-control-pad:14px;--lg-control-font:13px}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=lg]{--lg-control-size:40px;--lg-control-pad:16px;--lg-control-font:14px}.lg-button{height:var(--lg-control-size,40px);padding:0 var(--lg-control-pad,16px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);font:inherit;font-size:var(--lg-control-font,14px);cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;--lg-glass:var(--lg-field-glass);--lg-glass-active:var(--lg-field-glass-active);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;border:0;justify-content:center;align-items:center;gap:8px;transition:background-color .2s;display:inline-flex}.lg-button.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-button[data-icon]{padding-left:calc(var(--lg-control-pad,16px) - 4px)}.lg-button[data-icon=only]{width:var(--lg-control-size,40px);padding:0}.lg-button>svg{flex:none;width:20px;height:20px}.lg-button[data-tint]{background-color:var(--lg-glass)}.lg-button:is(:active,[data-pressed]){background-color:var(--lg-glass-active);transition-duration:0s}@media (hover:hover) and (pointer:fine){.lg-button:hover{background-color:var(--lg-glass-active)}}.lg-button:disabled{background-color:var(--lg-glass);opacity:.35;cursor:default}.lg-button[data-destructive]:not([data-tint]){--lg-tint:var(--lg-destructive)}.lg-button:is([data-tint],[data-destructive]){color:var(--lg-tint)}.lg-button[data-variant=filled]{--lg-button-fill:var(--lg-tint,var(--lg-fill));color:#fff}.lg-button[data-destructive]:not([data-variant=filled]){--lg-button-fill:color-mix(in srgb, var(--lg-tint) 86%, transparent);color:#fff}.lg-button:is([data-variant=filled],[data-destructive]),.lg-button:is([data-variant=filled],[data-destructive]):disabled{background-color:var(--lg-button-fill)}.lg-button:is([data-variant=filled],[data-destructive]):is(:active,[data-pressed]){background-color:color-mix(in srgb, var(--lg-button-fill) 85%, #000)}@media (hover:hover) and (pointer:fine){.lg-button:is([data-variant=filled],[data-destructive]):hover{background-color:color-mix(in srgb, var(--lg-button-fill) 88%, #fff)}.lg-button:is([data-variant=filled],[data-destructive]):hover:is(:active,[data-pressed]){background-color:color-mix(in srgb, var(--lg-button-fill) 85%, #000)}}.lg-button[data-morphing]{white-space:nowrap;justify-content:flex-start;overflow:clip}.lg-button-spinner{opacity:var(--lg-spin,1);scale:calc(.5 + .5 * var(--lg-spin,1))}.lg-button-spinner[data-slide]{margin-inline-end:calc((var(--lg-spin,1) - 1) * 20px)}.lg-button.lg-button[data-loading]{cursor:default}.lg-button.lg-button[data-loading]:not([data-variant=filled],[data-destructive]){background-color:var(--lg-glass)}.lg-button.lg-button[data-loading]:is([data-variant=filled],[data-destructive]){background-color:var(--lg-button-fill)}.lg-button:focus-visible,.lg-tab:focus-visible,.lg-switch:focus-visible,.lg-menu-item:focus-visible{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-tab-bar{--lg-tab-width:84px;--lg-tab-height:32px;--lg-tab-inset:4px;--lg-thumb-inset:0px;--lg-lens-grow-x:27px;--lg-lens-grow-y:20px;padding:var(--lg-tab-inset);border-radius:calc(var(--lg-tab-height) / 2 + var(--lg-tab-inset));touch-action:pan-y;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;display:inline-flex;position:relative}.lg-tab-bar-glass{border-radius:inherit;pointer-events:none;position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)>.lg-tab-bar-glass{--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along}:is(.lg-tab-bar,.lg-segmented)>.lg-tab-bar-glass.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-tab-bar-glass:before{content:"";border-radius:inherit;background:radial-gradient(circle 260px at var(--lg-x,20%) 50%, #ffffff17, #ffffff0b 60%, transparent);opacity:0;transition:opacity .16s;position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)[data-lifted] .lg-tab-bar-glass:before{opacity:1;transition-duration:.12s}.lg-tab-labels{--lg-room-x:calc(var(--lg-lens-grow-x) / 2 + 4px);--lg-room-y:calc(var(--lg-lens-grow-y) / 2 + 4px);z-index:1;margin:calc(var(--lg-room-y) * -1) calc(var(--lg-room-x) * -1);padding:var(--lg-room-y) var(--lg-room-x);pointer-events:none;will-change:transform;display:flex;position:relative}.lg-tab-lensed{top:var(--lg-tab-inset);left:var(--lg-tab-inset);color:var(--lg-tab-selected,var(--lg-foreground));visibility:hidden;position:absolute}:is(.lg-tab-bar,.lg-segmented)[data-lensing] .lg-tab-tint{visibility:hidden}.lg-tab,.lg-tab-copy{width:var(--lg-tab-width);height:var(--lg-tab-height);font:inherit;flex:none;justify-content:center;align-items:center;font-size:14px;display:flex}.lg-tab{z-index:1;border-radius:calc(var(--lg-tab-height) / 2);color:var(--lg-muted);cursor:pointer;pointer-events:auto;-webkit-touch-callout:none;background:0 0;border:0;padding:0;text-decoration:none;transition:color .2s;position:relative}.lg-tab:focus-visible{outline-offset:-2px}.lg-tab-face{display:contents}.lg-tab-bar:not([data-away]) .lg-tab[data-selected]>.lg-tab-face{color:#0000}.lg-tab-text{text-box:trim-both cap alphabetic;display:block}.lg-tab-bar[data-icons]{--lg-tab-width:72px;--lg-tab-height:52px;--lg-lens-grow-x:24px;--lg-lens-grow-y:16px;--lg-tab-selected:color-mix(in srgb, var(--lg-fill), var(--lg-tab-vivid))}.lg-tab-bar[data-icons] :is(.lg-tab,.lg-tab-copy){flex-direction:column;gap:1px;font-size:10px;font-weight:500}.lg-tab-bar[data-icons] .lg-tab{color:var(--lg-foreground)}.lg-tab-icon{display:flex}.lg-tab-icon>svg{width:26px;height:26px}@media (hover:hover) and (pointer:fine){.lg-tab:hover{color:var(--lg-foreground)}}.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb{top:calc(var(--lg-tab-inset) + var(--lg-thumb-inset));left:calc(var(--lg-tab-inset) + var(--lg-thumb-inset));width:calc(var(--lg-tab-width) - 2 * var(--lg-thumb-inset));height:calc(var(--lg-tab-height) - 2 * var(--lg-thumb-inset));border-radius:calc(var(--lg-tab-height) / 2 - var(--lg-thumb-inset));pointer-events:none;transform:translateX(calc(var(--lg-tab-width) * var(--lg-index,0)));will-change:transform;transition:opacity .14s;position:absolute}.lg-tab-tint{z-index:1;color:var(--lg-tab-selected,var(--lg-foreground));overflow:hidden}.lg-tab-row{height:var(--lg-tab-height);margin:calc(var(--lg-thumb-inset) * -1) 0 0 calc(var(--lg-thumb-inset) * -1);transform:translateX(calc(var(--lg-tab-width) * var(--lg-index,0) * -1));transform-origin:0 0;will-change:transform;display:flex}.lg-tab-lens.lg-glass{z-index:2;-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:0 calc(7px / var(--lg-lift-y,1)) calc(11px / var(--lg-lift-y,1)) color-mix(in srgb, var(--lg-lens-drop) calc(var(--lg-lift,0) * 100%), transparent);background-color:#0000;background-image:none;transition:opacity .14s,background-color .14s}.lg-tab-bar[data-lifted] .lg-tab-lens.lg-glass{background-color:var(--lg-lens);transition-duration:.1s}.lg-tab-lens:before{content:"";border-radius:inherit;background:var(--lg-selection);transition:opacity .14s;position:absolute;inset:0}.lg-tab-bar .lg-tab-lens:before{background:var(--lg-tab-selection)}.lg-tab-bar .lg-tab-tint{background-color:var(--lg-tab-well);transition:opacity .14s,background-color .14s}.lg-tab-bar[data-lifted] .lg-tab-tint{background-color:#0000;transition-duration:.1s}.lg-tab-bar[data-lensing] .lg-tab-tint{visibility:visible}.lg-tab-bar[data-lensing] .lg-tab-row{visibility:hidden}.lg-tab-bar .lg-tab-lensed{z-index:2}.lg-tab-lens[data-pressed]:after{opacity:.2}.lg-tab-bar[data-lifted] .lg-tab-lens:before{opacity:0;transition-duration:.1s}.lg-tab-rim{border-radius:inherit;opacity:var(--lg-lift,0);position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)[data-refracting] .lg-tab-rim{background:var(--lg-rim,none) 0 0 / 100% 100%}:is(.lg-tab-bar,.lg-segmented)[data-refracting][data-light] .lg-tab-rim{background-image:var(--lg-rim-bright,var(--lg-rim,none))}.lg-segmented[data-refracting][data-light] .lg-tab-lens.lg-glass,.lg-tab-bar[data-under][data-light] .lg-tab-lens.lg-glass{z-index:0}.lg-tab-bar[data-under][data-light] .lg-tab-lens.lg-glass,.lg-segmented[data-refracting][data-light] .lg-tab-rim{-webkit-backdrop-filter:var(--lg-filter,none);backdrop-filter:var(--lg-filter,none)}.lg-tab-bar[data-light] .lg-tab-lens:before{opacity:var(--lg-rest,1);transition:none}.lg-tab-bar[data-light] .lg-tab-lens.lg-glass{background-color:color-mix(in srgb, var(--lg-lens) calc(var(--lg-under,0) * 100%), transparent);transition:opacity .14s}:is(.lg-tab-bar,.lg-segmented)[data-hidden] :is(.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb),:is(.lg-tab-bar,.lg-segmented):not([data-ready]):not(:has([data-selected])) :is(.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb){opacity:0}.lg-segmented{--lg-tab-width:84px;--lg-tab-height:var(--lg-control-size,32px);--lg-tab-inset:0px;--lg-thumb-inset:2px;--lg-lens-grow-x:24px;--lg-lens-grow-y:16px;--lg-tab-selected:var(--lg-segment-label);border-radius:calc(var(--lg-tab-height) / 2);touch-action:pan-y;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;display:inline-flex;position:relative}.lg-segmented>.lg-tab-bar-glass{background-image:var(--lg-rim,none), linear-gradient(var(--lg-segment-track) 0 0)}.lg-segmented :is(.lg-tab,.lg-tab-copy){font-size:13px}.lg-segmented .lg-tab,.lg-segmented .lg-tab:hover{color:var(--lg-segment-label)}.lg-segmented :is(.lg-tab,.lg-tab-copy)[data-selected]{font-weight:500}.lg-segmented .lg-tab-tint{display:none}.lg-segmented-thumb{background:var(--lg-segment-thumb)}.lg-segmented[data-lifted] .lg-segmented-thumb{opacity:0;transition-duration:.1s}.lg-segmented .lg-tab-lens:before{content:none}.lg-segmented[data-lifted] .lg-tab-lens.lg-glass{background-color:var(--lg-segment-lens);transition-duration:.1s}.lg-input{box-sizing:border-box;width:100%;max-width:360px;height:var(--lg-control-size,40px);padding:0 var(--lg-control-pad,14px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;align-items:center;gap:10px;display:flex}.lg-input.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-input input{min-width:0;height:100%;color:inherit;font:inherit;font-size:var(--lg-control-font,14px);background:0 0;border:0;outline:0;flex:1;padding:0}.lg-input input::placeholder{color:var(--lg-placeholder)}.lg-input input::-webkit-search-cancel-button{display:none}.lg-input-icon{width:16px;height:16px;color:var(--lg-placeholder);opacity:var(--lg-vibrant-icon);flex:none;place-items:center;display:grid}.lg-input-icon>svg{width:100%;height:100%}.lg-input[data-drawn] input:placeholder-shown,.lg-input[data-drawn] .lg-input-icon{mix-blend-mode:var(--lg-vibrant-blend)}.lg-input[data-drawn] input:placeholder-shown{caret-color:var(--lg-vibrant)}.lg-input[data-drawn] input::placeholder,.lg-input[data-drawn] .lg-input-icon{color:var(--lg-vibrant)}.lg-input[data-focus-ring]{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-input-trailing{color:var(--lg-placeholder);flex:none;align-items:center;gap:6px;font-size:12px;display:flex}.lg-input-trailing kbd{box-sizing:border-box;min-width:20px;height:20px;color:var(--lg-muted);background:var(--lg-within);box-shadow:inset 0 0 0 .5px color-mix(in srgb, currentColor 30%, transparent);border-radius:6px;place-items:center;padding:0 5px;font:500 12px/1 ui-monospace,SFMono-Regular,Menlo,monospace;display:grid}.lg-input-trailing:has(>kbd:only-child){margin-inline-end:-4px}.lg-input-clear{width:32px;height:min(32px,100%);color:var(--lg-input-clear);cursor:pointer;background:0 0;border:0;border-radius:50%;flex:none;place-items:center;margin-inline-end:-10px;padding:0;display:grid}.lg-input-clear svg{width:14px;height:14px}.lg-input-clear:active{color:var(--lg-foreground)}.lg-input:has(input:disabled){color:var(--lg-placeholder)}.lg-input input:disabled{-webkit-text-fill-color:currentColor;opacity:1}.lg-input:has(input:disabled) .lg-input-icon,.lg-input input:disabled::placeholder{opacity:.5}.lg-switch-thumb,.lg-slider-thumb{--lg-settled:calc(1 - var(--lg-lift,0));--lg-thumb-blur:calc(2px * var(--lg-settled) + var(--lg-thumb-frost,.5px) * var(--lg-lift,0));pointer-events:none;-webkit-backdrop-filter:blur(var(--lg-thumb-blur)) brightness(calc(1 + .15 * var(--lg-settled))) saturate(1.5);backdrop-filter:blur(var(--lg-thumb-blur)) brightness(calc(1 + .15 * var(--lg-settled))) saturate(1.5);border-radius:999px;position:absolute}.lg-ahead-thumb{-webkit-backdrop-filter:blur(2px)brightness(1.15)saturate(1.5);backdrop-filter:blur(2px)brightness(1.15)saturate(1.5)}.lg-switch-thumb,.lg-slider-thumb,.lg-ahead-thumb{box-shadow:0 6px 24px #0003,inset 0 0 0 1.5px #ffffff80,inset 0 2px 1px #ffffff73,inset 2px 7px 24px #00000017,inset -2px -7px 24px #ffffff29}.lg-ahead-thumb{border-radius:999px;width:55px;height:34px;position:absolute;top:40px;left:40px}.lg-thumb-face{border-radius:inherit;background:#fff;position:absolute;inset:0}.lg-switch{--lg-scale:calc(26 / 67);width:calc(160px * var(--lg-scale));height:calc(67px * var(--lg-scale));height:round(calc(67px * var(--lg-scale)), 2px);cursor:pointer;touch-action:pan-y;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:999px;flex:none;padding:0;position:relative}.lg-switch:before{content:"";inset:min(0px, calc((67px * var(--lg-scale) - 44px) / 2)) -8px;position:absolute}.lg-switch-bed{pointer-events:none;position:absolute;inset:-6px -12px}.lg-switch-track,.lg-switch-fill{border-radius:999px;position:absolute}.lg-switch-track{background:var(--lg-off,var(--lg-track));inset:6px 12px}.lg-switch-fill{background:var(--lg-on);opacity:0;inset:0}.lg-switch-inset{visibility:hidden}.lg-switch-inset .lg-switch-track{width:calc((100% - 24px) * (.85 + .1 * var(--lg-lift,0)));height:calc((100% - 12px) * .75 * (.525 + .45 * var(--lg-lift,0)));margin:auto;inset:0}.lg-switch-thumb{top:50%;left:calc(-21.95px * var(--lg-scale));width:calc(146px * var(--lg-scale));height:calc(92px * var(--lg-scale));transform:translateY(-50%)scale(.65)}.lg-switch[aria-checked=true] .lg-switch-fill{opacity:1}.lg-switch[aria-checked=true] .lg-switch-thumb{transform:translate(calc(57.9px * var(--lg-scale)), -50%) scale(.65)}.lg-switch:disabled{opacity:.35;cursor:default}.lg-slider{width:100%;height:40px;position:relative}.lg-slider-bed{pointer-events:none;position:absolute;inset:-4px -16px}.lg-slider-track{background:var(--lg-rail);border-radius:3px;height:6px;position:absolute;inset:21px 16px auto}.lg-slider-fill{width:calc((100% - 36px) * var(--lg-progress) + 18px);border-radius:inherit;background:var(--lg-fill);height:100%;display:block}.lg-slider-magnified{visibility:hidden}.lg-slider-magnified .lg-slider-track{height:calc(var(--lg-slider-line,8px) * (.6 + .4 * var(--lg-lift,0)));border-radius:999px;margin:auto 0;inset:0 16px}.lg-slider-magnified .lg-slider-fill{--lg-travel:calc((100% - 36px) * var(--lg-progress));width:calc(var(--lg-travel) + min(18px, var(--lg-travel) * 4) + max(0px, 18px - (100% - 36px - var(--lg-travel)) * 4))}.lg-slider-thumb{top:0;left:calc((100% - 36px) * var(--lg-progress) - 12px);width:60px;height:40px;scale:.6}.lg-slider input{z-index:1;cursor:pointer;appearance:none;touch-action:pan-y;-webkit-tap-highlight-color:transparent;background:0 0;outline:none;width:100%;height:40px;margin:0;display:block;position:relative}.lg-slider input::-webkit-slider-runnable-track{background:0 0;height:6px}.lg-slider input::-webkit-slider-thumb{width:36px;height:40px;box-shadow:none;opacity:0;touch-action:none;appearance:none;background:0 0;border:0;margin-top:-17px}.lg-slider input::-moz-range-track{background:0 0;height:6px}.lg-slider input::-moz-range-thumb{width:36px;height:40px;box-shadow:none;opacity:0;background:0 0;border:0}.lg-slider:has(input:focus-visible) .lg-slider-thumb{outline:2px solid var(--lg-ring);outline-offset:3px}.lg-slider:has(input:disabled){opacity:.35}.lg-slider input:disabled{cursor:default}.lg-menu{display:inline-flex;position:relative}.lg-menu-card{z-index:10;box-sizing:border-box;width:200px;color:var(--lg-foreground);transform-origin:calc(100% - 20px) 20px;touch-action:none;-webkit-user-select:none;user-select:none;border-radius:20px;font-size:14px;position:absolute;top:0;right:0}.lg-menu-card[data-held=start]{transform-origin:20px 20px;left:0;right:auto}.lg-menu-card[data-side=top]{top:auto;bottom:0}.lg-menu-card[data-phase=leaving]{pointer-events:none}.lg-menu-card[data-phase=ahead]{opacity:.01;pointer-events:none;position:fixed;top:0;left:0}.lg-menu-card[data-phase=ahead] .lg-menu-surface{left:0;right:auto}.lg-menu-surface.lg-glass{--lg-blur:12px;border-radius:inherit;width:100%;height:100%;box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 12px 40px var(--lg-shadow);pointer-events:none;position:absolute;top:0;right:0}.lg-menu-surface.lg-glass[data-rim]{box-shadow:0 12px 40px var(--lg-shadow)}.lg-menu-card[data-held=start] .lg-menu-surface{left:0;right:auto}.lg-menu-card[data-morphing] .lg-menu-surface.lg-glass{--lg-drop-edge:calc(1 - var(--lg-landed,0));box-shadow:inset 0 0 0 .5px color-mix(in srgb, var(--lg-edge) calc(var(--lg-drop-edge) * 100%), transparent), inset 0 1px 1px rgb(255 255 255/calc(.22 * var(--lg-drop-edge))), inset 0 -1px 1px rgb(255 255 255/calc(.08 * var(--lg-drop-edge))), inset 0 0 10px rgb(255 255 255/calc(.12 * var(--lg-drop-edge))), 0 12px 40px var(--lg-shadow);background-image:none}.lg-menu-card[data-morphing] .lg-menu-surface.lg-glass:not([data-drawn]):before{content:"";border-radius:inherit;background:var(--lg-rim,none) 0 0 / 100% 100%;opacity:var(--lg-landed,0);position:absolute;inset:0}.lg-menu-glyph{pointer-events:none;place-items:center;width:40px;height:40px;display:grid;position:absolute;top:0;right:0}.lg-menu-card[data-held=start] .lg-menu-glyph{left:0;right:auto}.lg-menu-glyph>svg{width:20px;height:20px}.lg-menu-content{flex-direction:column;padding:6px;display:flex;position:relative}.lg-menu-card:after{content:"";border-radius:inherit;pointer-events:none;opacity:0;background:linear-gradient(135deg,#ffffff1c,#ffffff06);transition:opacity .12s ease-out;position:absolute;inset:0}.lg-menu-card[data-pressed]:after{opacity:1}.lg-menu-plate{background:var(--lg-highlight);opacity:0;pointer-events:none;border-radius:14px;transition:transform .1s cubic-bezier(.2,.8,.2,1),opacity 80ms ease-out;position:absolute;top:0;left:0}.lg-menu-item{z-index:1;min-height:32px;color:inherit;font:inherit;text-align:left;cursor:pointer;background:0 0;border:0;border-radius:14px;align-items:center;gap:10px;padding:6px 12px;display:flex;position:relative}.lg-menu-icon{flex:none;justify-content:center;align-items:center;width:20px;height:20px;display:flex}.lg-menu-icon>svg{width:18px;height:18px}.lg-menu-item:focus-visible{outline-offset:-2px;background:var(--lg-highlight)}@media (hover:hover) and (pointer:fine){.lg-menu-item:hover:not(:disabled){background:var(--lg-highlight)}}.lg-menu-card[data-scrubbing] .lg-menu-item{background:0 0;outline:none}.lg-menu-item[data-destructive]{color:var(--lg-destructive)}.lg-menu-item:disabled{opacity:.38;cursor:default}.lg-menu-separator{border-top:.5px solid var(--lg-separator);flex:none;margin:7px 11px}@media (pointer:coarse){.lg-context-menu{-webkit-touch-callout:none;-webkit-user-select:none;user-select:none}}.lg-menu-card.lg-context-menu-card{z-index:20;background:0 0;border:0;outline:none;width:max-content;min-width:200px;max-width:min(320px,100vw - 16px);margin:0;padding:0;position:fixed;inset:auto;overflow:visible}.lg-context-menu-card .lg-menu-surface{left:0;right:auto}.lg-context-menu-card[data-x=end] .lg-menu-surface{left:auto;right:0}.lg-context-menu-card[data-y=end] .lg-menu-surface{top:auto;bottom:0}.lg-context-menu-card .lg-menu-content{transform-origin:0 0}.lg-context-menu-card[data-x=end] .lg-menu-content{transform-origin:100% 0}.lg-context-menu-card[data-y=end] .lg-menu-content{transform-origin:0 100%}.lg-context-menu-card[data-x=end][data-y=end] .lg-menu-content{transform-origin:100% 100%}.lg-context-menu-card[data-phase=ahead]{top:0;left:0}.lg-combobox{width:100%;max-width:360px;display:flex;position:relative}.lg-combobox-field.lg-input{max-width:none;padding-inline-end:40px}.lg-combobox-toggle{top:50%;width:28px;height:28px;color:var(--lg-foreground);opacity:.6;cursor:pointer;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:50%;place-items:center;margin-top:-14px;padding:0;display:grid;position:absolute;inset-inline-end:6px}.lg-combobox-toggle>svg{transition:transform .2s cubic-bezier(.2,.8,.2,1)}.lg-combobox-toggle[aria-expanded=true]>svg{transform:rotate(180deg)}.lg-combobox[data-disabled] .lg-combobox-toggle{opacity:.3;cursor:default}.lg-combobox-card{z-index:20;box-sizing:border-box;color:var(--lg-foreground);background:0 0;border:0;border-radius:20px;margin:0;padding:0;font-size:14px;position:fixed;inset:auto;overflow:visible}.lg-combobox-card>.lg-menu-surface{transform-origin:50% 0}.lg-combobox-card[data-side=top]>.lg-menu-surface,.lg-combobox-card[data-side=top]>.lg-combobox-list{transform-origin:50% 100%}.lg-combobox-card[data-phase=leaving]{pointer-events:none}.lg-combobox-card[data-phase=ahead]{opacity:.01;pointer-events:none}.lg-combobox-list{box-sizing:border-box;max-height:min(var(--lg-combobox-height,264px), var(--lg-combobox-room,264px));border-radius:inherit;overscroll-behavior:contain;transform-origin:50% 0;flex-direction:column;padding:6px;scroll-padding-block:6px;display:flex;position:relative;overflow-y:auto}.lg-combobox-list>.lg-menu-plate{width:calc(100% - 12px);left:6px}.lg-combobox-option{box-sizing:border-box;cursor:pointer;-webkit-user-select:none;user-select:none;border-radius:14px;flex:none;justify-content:space-between;align-items:center;gap:10px;min-height:32px;padding:6px 12px;display:flex;position:relative}.lg-combobox-option>span{text-overflow:ellipsis;white-space:nowrap;min-width:0;overflow:hidden}.lg-combobox-option>svg{flex:none}.lg-combobox-option[aria-disabled=true]{opacity:.38;cursor:default}.lg-combobox-empty{opacity:.6;padding:8px 12px}@media (prefers-reduced-motion:reduce){.lg-menu-plate{transition:opacity 80ms ease-out}.lg-menu-card,.lg-combobox-card{animation:.1s ease-out lg-menu-fade}}@keyframes lg-menu-fade{0%{opacity:0}}@media (prefers-reduced-transparency:reduce),(prefers-contrast:more){.lg-glass{background-color:canvas;background-image:linear-gradient(var(--lg-glass), var(--lg-glass));-webkit-backdrop-filter:none;backdrop-filter:none}.lg-switch-thumb,.lg-slider-thumb{-webkit-backdrop-filter:none;backdrop-filter:none}.lg-thumb-face{opacity:1!important}.lg-drawn{display:none}.lg-input[data-drawn] :is(input,.lg-input-icon){mix-blend-mode:normal;caret-color:auto}.lg-input[data-drawn] input::placeholder,.lg-input[data-drawn] .lg-input-icon{color:var(--lg-placeholder)}}@media (prefers-contrast:more){.lg-glass{outline:1px solid color-mix(in srgb, currentColor 55%, transparent);outline-offset:-1px}}.lg-sheet,.lg-dialog{width:100%;max-width:none;height:100%;max-height:none;color:var(--lg-foreground);background:0 0;border:0;margin:0;padding:0;position:fixed;inset:0;overflow:clip}.lg-sheet:not([open]),.lg-dialog:not([open]){display:none}:is(.lg-sheet,.lg-dialog)[data-ahead]:not([open]){opacity:.01;pointer-events:none;display:block}.lg-dialog[data-ahead]:not([open]){place-items:center;display:grid}[data-ahead]>.lg-sheet-panel{min-height:320px}[data-ahead]>.lg-dialog-card{min-height:150px}[data-ahead]>.lg-modal-card{min-height:320px}.lg-sheet::backdrop,.lg-dialog::backdrop{background:0 0}.lg-sheet-scrim,.lg-dialog-scrim{background:var(--lg-scrim,#0003);opacity:0;position:absolute;inset:0}.lg-sheet-panel.lg-glass{--lg-blur:16px;--lg-sheet-gap:8px;right:0;bottom:max(var(--lg-sheet-inset,var(--lg-sheet-gap)), env(safe-area-inset-bottom,0px));box-sizing:border-box;width:min(100% - 2 * var(--lg-sheet-inset,var(--lg-sheet-gap)), var(--lg-sheet-width,580px));max-height:calc(100% - 2 * var(--lg-sheet-inset,var(--lg-sheet-gap)) - 18px);border-radius:var(--lg-sheet-radius,36px);box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 12px 40px var(--lg-shadow);touch-action:none;will-change:transform;flex-direction:column;margin:0 auto;display:flex;position:absolute;left:0}@media (min-width:700px){.lg-sheet-panel.lg-glass{--lg-sheet-gap:20px}}.lg-sheet-panel.lg-glass[data-full-width]{--lg-sheet-tail:96px;bottom:calc(-1 * var(--lg-sheet-tail));width:auto;max-height:calc(100% - 24px + var(--lg-sheet-tail));padding-bottom:calc(var(--lg-sheet-tail) + env(safe-area-inset-bottom,0px));border-radius:var(--lg-sheet-radius,28px);margin:0}.lg-sheet-panel.lg-glass[data-rim]{box-shadow:0 12px 40px var(--lg-shadow)}.lg-sheet-panel[data-dragging]{cursor:grabbing;-webkit-user-select:none;user-select:none}.lg-sheet-handle{z-index:1;background:var(--lg-track);border-radius:2.5px;flex:none;order:-2;width:36px;height:5px;margin:6px auto 0;position:relative}.lg-sheet-bar{z-index:1;box-sizing:border-box;flex:none;order:-1;grid-template-columns:minmax(max-content,1fr) minmax(0,auto) minmax(max-content,1fr);align-items:center;column-gap:10px;min-height:52px;padding:6px 10px 0;display:grid;position:relative}.lg-sheet-bar>*{grid-row:1}.lg-sheet-handle+.lg-sheet-bar,.lg-sheet-scroll+.lg-sheet-bar{margin-top:-5px}.lg-sheet-bar .lg-sheet-title{color:inherit;letter-spacing:normal;text-align:center;text-overflow:ellipsis;text-transform:none;white-space:nowrap;border:0;grid-column:2;margin:0;padding:0;font-family:inherit;font-size:17px;font-style:normal;font-weight:600;line-height:22px;text-decoration:none;overflow:hidden}.lg-sheet-bar .lg-sheet-title:has(>:is(.lg-glass,.lg-segmented)){font-size:inherit;font-weight:400;line-height:inherit;overflow:visible}.lg-sheet-close,.lg-sheet-action{grid-column:3;justify-self:end}.lg-sheet-close[data-side=near],.lg-sheet-bar:has(>.lg-sheet-action)>.lg-sheet-close{grid-column:1;justify-self:start}button.lg-sheet-handle{z-index:2;cursor:grab;-webkit-tap-highlight-color:transparent;border:0;padding:0;position:relative}button.lg-sheet-handle:after{content:"";position:absolute;inset:-8px -40px -10px}button.lg-sheet-handle:focus-visible{outline:2px solid var(--lg-ring);outline-offset:3px}.lg-sheet-panel:has(>.lg-sheet-handle){--lg-sheet-over:11px}.lg-sheet-panel:has(>.lg-sheet-bar){--lg-sheet-over:52px}.lg-sheet-panel:has(>.lg-sheet-handle):has(>.lg-sheet-bar){--lg-sheet-over:58px}.lg-sheet-scroll.lg-scroll{--lg-edge-top-size:calc(var(--lg-sheet-over,0px) + 16px);margin-top:calc(-1 * var(--lg-sheet-over,0px));flex:1}.lg-sheet-panel:has(>.lg-sheet-bar)>.lg-sheet-scroll.lg-scroll{--lg-edge-top-size:var(--lg-sheet-over)}.lg-sheet-body{box-sizing:border-box;width:100%;max-width:var(--lg-sheet-width,580px);min-height:0;padding:calc(16px + var(--lg-sheet-over,0px)) 20px 20px;scroll-padding-top:var(--lg-sheet-over,0px);overscroll-behavior:contain;flex:1;margin:0 auto;overflow:hidden}.lg-sheet-panel[data-top] .lg-sheet-body{touch-action:pan-y;overflow-y:auto}.lg-dialog[open]{place-items:center;display:grid}.lg-dialog-card.lg-glass{--lg-blur:16px;box-sizing:border-box;width:min(100% - 32px, var(--lg-dialog-width,300px));border-radius:var(--lg-dialog-radius,26px);max-height:calc(100% - 32px);box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 16px 48px var(--lg-shadow);will-change:transform, opacity;flex-direction:column;padding:20px 16px 16px;font-size:13px;line-height:1.3;display:flex;overflow:auto}.lg-dialog-card.lg-glass[data-rim]{box-shadow:0 16px 48px var(--lg-shadow)}.lg-dialog[data-over]>.lg-dialog-card.lg-glass{--lg-glass:var(--lg-surface);--lg-blur:30px}.lg-dialog[data-over]>.lg-dialog-scrim{background:var(--lg-scrim-over,#0000005c)}.lg-dialog-card .lg-dialog-title{letter-spacing:0;border:0;margin:0 4px;padding:0;font-size:13px;font-weight:700;line-height:1.3}.lg-dialog-card .lg-dialog-description{color:var(--lg-foreground);margin:8px 4px 0;padding:0;font-size:13px;line-height:1.3}.lg-dialog-actions{gap:8px;margin-top:16px;display:flex}.lg-dialog-actions>*{flex:1;justify-content:center}.lg-dialog-actions>.lg-button.lg-glass[data-within]:not([data-variant=filled]){--lg-glass:var(--lg-dialog-action);--lg-glass-active:var(--lg-dialog-action-active)}.lg-dialog-actions:has(>:nth-child(3)){flex-direction:column}.lg-dialog-actions:has(>:nth-child(3))>*{flex:none}.lg-modal-card.lg-dialog-card.lg-glass{width:min(100% - 32px, var(--lg-modal-width,520px));max-height:min(100% - 64px, var(--lg-modal-height,100%));--lg-glass:var(--lg-surface);--lg-blur:30px;border-radius:var(--lg-modal-radius,16px);padding:0;font-size:15px;line-height:1.4;overflow:hidden}.lg-modal-scroll{flex:1}.lg-modal-body{overscroll-behavior:contain;flex:1;min-height:0;padding:20px;overflow:auto}.lg-modal-bar.lg-sheet-bar{z-index:1;min-height:48px;padding:0 10px;position:absolute;inset:0 0 auto}.lg-modal-bar.lg-sheet-bar:not(:has(>.lg-sheet-title>:is(.lg-glass,.lg-segmented))){grid-template-columns:auto minmax(0,1fr) auto}.lg-modal-bar .lg-sheet-title:not(:has(>:is(.lg-glass,.lg-segmented))){text-align:start;font-size:13px;font-weight:700;line-height:16px}.lg-modal-card:has(>.lg-modal-bar) .lg-modal-scroll{--lg-edge-top-size:48px}.lg-modal-card:has(>.lg-modal-bar) .lg-modal-body{padding-top:68px;scroll-padding-top:68px}.lg-modal-footer{flex-wrap:wrap;flex:none;justify-content:flex-end;gap:8px;padding:0 20px 20px;display:flex}.lg-scroll{--lg-edge-top:0;--lg-edge-top-size:24px;--lg-edge-bottom:0;--lg-edge-bottom-size:0px;flex-direction:column;min-height:0;display:flex;position:relative}.lg-scroll[data-soften=filter]{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=filter][data-foot]{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size), #000 calc(100% - var(--lg-edge-bottom-size)), #000c calc(100% - .85 * var(--lg-edge-bottom-size)), #00000080 calc(100% - .6 * var(--lg-edge-bottom-size)), #0006 100%)}.lg-scroll{--lg-scroll-around:var(--lg-glass)}@supports (color:rgb(from red r g b / calc(alpha * 2))){.lg-scroll[data-soften=filter]>:not(.lg-scroll-edge){--lg-glass:rgb(from var(--lg-scroll-around) r g b / calc(alpha * (2 - alpha)))}}.lg-scroll-edge{height:var(--lg-edge-top-size);pointer-events:none;display:none;position:absolute;inset:0 0 auto}.lg-scroll[data-soften=backdrop][data-under]>.lg-scroll-edge:not([data-foot]),.lg-scroll[data-soften=backdrop][data-over]>.lg-scroll-edge[data-foot]{display:block}.lg-scroll-edge[data-foot]{height:var(--lg-edge-bottom-size);inset:auto 0 0}.lg-sheet-scroll{border-radius:inherit}.lg-sheet-scroll>.lg-scroll-edge{border-start-start-radius:inherit;border-start-end-radius:inherit;overflow:hidden}.lg-scroll-edge>i{--lg-edge-blur:2px;--lg-edge-end:100%;--lg-edge-mask:linear-gradient(to bottom, #000 calc(var(--lg-edge-end) - 40%), transparent var(--lg-edge-end));opacity:var(--lg-edge-top);-webkit-backdrop-filter:blur(var(--lg-edge-blur));backdrop-filter:blur(var(--lg-edge-blur));-webkit-mask-image:var(--lg-edge-mask);-webkit-mask-image:var(--lg-edge-mask);mask-image:var(--lg-edge-mask);position:absolute;inset:0}.lg-scroll-edge[data-foot]>i{--lg-edge-mask:linear-gradient(to top, #000 calc(var(--lg-edge-end) - 40%), transparent var(--lg-edge-end));opacity:var(--lg-edge-bottom)}.lg-scroll-edge:not([data-bar],[data-foot]):after{content:"";opacity:calc(.7 * var(--lg-edge-top));background:linear-gradient(to bottom, var(--lg-scroll-around), transparent 90%);position:absolute;inset:0}.lg-scroll-edge>i:nth-child(2){--lg-edge-blur:4px;--lg-edge-end:92%}.lg-scroll-edge>i:nth-child(3){--lg-edge-blur:6px;--lg-edge-end:82%}.lg-scroll-edge>i:nth-child(4){--lg-edge-blur:10px;--lg-edge-end:70%}.lg-scroll[data-soften=backdrop]:has(>.lg-scroll-edge[data-bar])>:first-child{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=backdrop][data-foot]>:first-child{--lg-edge-fade:linear-gradient(to top, #0006 0, #00000080 calc(.6 * var(--lg-edge-bottom-size)), #000c calc(.85 * var(--lg-edge-bottom-size)), #000 var(--lg-edge-bottom-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=backdrop][data-foot]:has(>.lg-scroll-edge[data-bar])>:first-child{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size), #000 calc(100% - var(--lg-edge-bottom-size)), #000c calc(100% - .85 * var(--lg-edge-bottom-size)), #00000080 calc(100% - .6 * var(--lg-edge-bottom-size)), #0006 100%)}.lg-scroll[data-soften]>:first-child{scrollbar-width:none}.lg-scroll[data-soften]>:first-child::-webkit-scrollbar{display:none}.lg-scroller{inset-block:var(--lg-edge-top-size) var(--lg-edge-bottom-size);overscroll-behavior:contain;outline:none;min-width:16px;display:none;position:absolute;inset-inline-end:0;overflow:hidden scroll}.lg-scroll[data-soften]>.lg-scroller{display:block}.lg-scroller>i{width:1px;display:block}.lg-scroll[data-soften]>:first-child{margin-inline-end:var(--lg-scroll-gutter,0px)}.lg-scroll-area{flex:1}.lg-scroll-view{flex:1;min-height:0;overflow:hidden auto}.lg-scroll-area[data-bar]>.lg-scroll-view{padding-top:var(--lg-edge-top-size);scroll-padding-top:var(--lg-edge-top-size)}.lg-scroll-area[data-foot]>.lg-scroll-view{padding-bottom:var(--lg-edge-bottom-size);scroll-padding-bottom:var(--lg-edge-bottom-size)}.lg-sidebar-wrapper{--lg-sidebar-inset:8px;box-sizing:border-box;width:100%;min-height:100svh;display:flex;position:relative}.lg-sidebar-inset{flex-direction:column;flex:1;min-width:0;display:flex;position:relative}@property --lg-sidebar-trigger-room{syntax:"<length>";inherits:true;initial-value:0}.lg-sidebar-wrapper,.lg-sidebar{--lg-sidebar-open:.45s cubic-bezier(.25, .8, .3, 1);--lg-sidebar-close:.33s cubic-bezier(.15, .75, .25, 1);--lg-sidebar-ease:var(--lg-sidebar-open);--lg-sidebar-room:calc(var(--lg-sidebar-width,240px) + var(--lg-sidebar-inset,0px))}.lg-sidebar{box-sizing:border-box;width:calc(var(--lg-sidebar-room) + 4px);padding:var(--lg-sidebar-inset,0px);transition:width var(--lg-sidebar-ease), padding var(--lg-sidebar-ease);flex:none;justify-content:flex-end;margin-inline-end:-4px;padding-inline-end:4px;display:flex;overflow:clip}@supports (transition-timing-function:linear(0, 1)){.lg-sidebar-wrapper,.lg-sidebar{--lg-sidebar-open:.45s linear(0, .066, .203, .356, .497, .617, .714, .789, .847, .89, .922, .945, .962, .974, .982, .988, .992, .995, .998, .999, 1);--lg-sidebar-close:.33s linear(0, .148, .267, .385, .481, .578, .652, .726, .778, .83, .867, .896, .919, .941, .956, .967, .978, .985, .993, 1)}}.lg-sidebar[data-state=collapsed]{--lg-sidebar-ease:var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=icon]),.lg-sidebar[data-state=collapsed][data-collapsible=icon]{--lg-sidebar-room:calc(var(--lg-sidebar-width-icon,50px) + var(--lg-sidebar-inset,0px))}.lg-sidebar[data-side=end]{padding-inline:4px var(--lg-sidebar-inset,0px);justify-content:flex-start;margin-inline:-4px 0}.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]{width:0;margin-inline:0;padding-inline:0}.lg-sidebar[data-state=collapsed][data-collapsible=icon]{width:calc(var(--lg-sidebar-width-icon,50px) + var(--lg-sidebar-inset,0px) + 4px)}.lg-sidebar-wrapper>.lg-sidebar:not([data-mobile]){z-index:10;width:calc(var(--lg-sidebar-width,240px) + var(--lg-sidebar-inset,0px) + 24px);padding:var(--lg-sidebar-inset,0px);pointer-events:none;justify-content:flex-start;margin:0;padding-inline-end:24px;transition:none;position:absolute;inset-block:0;inset-inline-start:0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end]:not([data-mobile]){padding-inline:24px var(--lg-sidebar-inset,0px);justify-content:flex-end;inset-inline:auto 0}.lg-sidebar-wrapper>.lg-sidebar:not([data-mobile])>.lg-sidebar-panel{pointer-events:auto}.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])>.lg-sidebar-panel,.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):dir(rtl)>.lg-sidebar-panel{translate:calc(100% + var(--lg-sidebar-inset,0px) + 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):dir(rtl)>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}@supports not selector(:dir(rtl)){.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):is([dir=rtl],[dir=rtl] *)>.lg-sidebar-panel{translate:calc(100% + var(--lg-sidebar-inset,0px) + 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):is([dir=rtl],[dir=rtl] *)>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}}@property --lg-sidebar-gone{syntax:"<number>";inherits:false;initial-value:0}.lg-sidebar-bar{--lg-sidebar-gone:0;--lg-sidebar-span:var(--lg-sidebar-width,240px);--lg-sidebar-slide:calc(var(--lg-sidebar-span) + var(--lg-sidebar-inset,0px) + 1px);--lg-sidebar-trigger-at:max(var(--lg-sidebar-trigger-offset,calc(var(--lg-sidebar-inset,0px) + 8px)), calc(var(--lg-sidebar-inset,0px) + var(--lg-sidebar-span) - 44px - var(--lg-sidebar-gone) * var(--lg-sidebar-slide)));z-index:1;inset-block:calc(var(--lg-sidebar-inset,0px) + 8px);pointer-events:none;transition:--lg-sidebar-gone var(--lg-sidebar-ease);align-items:flex-start;display:flex;position:absolute;inset-inline-start:var(--lg-sidebar-trigger-at)}.lg-sidebar[data-side=end]>.lg-sidebar-bar{inset-inline:auto var(--lg-sidebar-trigger-at)}.lg-sidebar[data-mobile]>.lg-sidebar-bar{--lg-sidebar-span:min(var(--lg-sidebar-width-mobile,280px), 100% - 2 * var(--lg-sidebar-inset,0px));--lg-sidebar-slide:calc(var(--lg-sidebar-span) + var(--lg-sidebar-inset,0px))}.lg-sidebar[data-state=collapsed]:is([data-collapsible=offcanvas],[data-mobile])>.lg-sidebar-bar{--lg-sidebar-gone:1}.lg-sidebar[data-collapsible=icon]:not([data-mobile])>.lg-sidebar-bar{transition:inset var(--lg-sidebar-ease)}.lg-sidebar[data-state=collapsed][data-collapsible=icon]:not([data-mobile])>.lg-sidebar-bar{inset-inline-start:calc(var(--lg-sidebar-inset,0px) + (var(--lg-sidebar-width-icon,50px) - 36px) / 2)}.lg-sidebar[data-state=collapsed][data-collapsible=icon][data-side=end]:not([data-mobile])>.lg-sidebar-bar{inset-inline:auto calc(var(--lg-sidebar-inset,0px) + (var(--lg-sidebar-width-icon,50px) - 36px) / 2)}.lg-sidebar-bar>.lg-sidebar-trigger{top:calc(var(--lg-sidebar-inset,0px) + 8px);pointer-events:auto;width:36px;height:36px;position:sticky}.lg-sidebar-trigger.lg-button{transition:none}.lg-sidebar-trigger.lg-button:is(:active,[data-pressed]){background-color:var(--lg-glass);background-image:linear-gradient(var(--lg-selection), var(--lg-selection)), var(--lg-rim,none)}@media (hover:hover) and (pointer:fine){.lg-sidebar-trigger.lg-button:hover:not(:active,[data-pressed]){background-color:var(--lg-glass);background-image:linear-gradient(var(--lg-hover), var(--lg-hover)), var(--lg-rim,none)}}.lg-sidebar-trigger-slot{flex:none;align-self:flex-end;width:34px;height:34px}@property --lg-sidebar-away{syntax:"<number>";inherits:false;initial-value:0}@property --lg-sidebar-edge{syntax:"<length>";inherits:false;initial-value:0}.lg-sidebar-wrapper{--lg-sidebar-away:0;--lg-sidebar-trigger-room:0px;transition:--lg-sidebar-away var(--lg-sidebar-open)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-away:1;transition:--lg-sidebar-away var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-trigger-room:max(0px, 44px - var(--lg-sidebar-room) * (1 - var(--lg-sidebar-away)))}@supports (width:round(down, 1.5px, 1px)){.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-pixel:1px;--lg-sidebar-edge:calc(var(--lg-sidebar-room) * (1 - var(--lg-sidebar-away)));--lg-sidebar-trigger-room:max(0px, 44px - max(round(down, var(--lg-sidebar-edge), var(--lg-sidebar-pixel)), min(var(--lg-sidebar-pixel), var(--lg-sidebar-edge) * 1000)))}@media (-webkit-min-device-pixel-ratio:2),(min-resolution:2x){.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-pixel:.5px}}}.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-mobile]){--lg-sidebar-trigger-room:44px}.lg-sidebar-wrapper>.lg-sidebar-inset{transition:border-width var(--lg-sidebar-ease);border:0 solid #0000}.lg-sidebar-wrapper[data-resizing],.lg-sidebar-wrapper[data-resizing]>.lg-sidebar,.lg-sidebar-wrapper[data-resizing]>.lg-sidebar>*,.lg-sidebar-wrapper[data-resizing]>.lg-sidebar-inset,.lg-sidebar-wrapper[data-resizing] .lg-sidebar-trigger>svg{transition:none!important;animation:none!important}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed])>.lg-sidebar-inset{--lg-sidebar-ease:var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar:not([data-mobile],[data-side=end]))>.lg-sidebar-inset{border-inline-start-width:var(--lg-sidebar-room)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-side=end]:not([data-mobile]))>.lg-sidebar-inset{border-inline-end-width:var(--lg-sidebar-room)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]))>.lg-sidebar-inset{border-inline-width:0}.lg-sidebar-panel.lg-glass{--lg-blur:16px;background-color:var(--lg-sidebar-glass);top:var(--lg-sidebar-inset,0px);box-sizing:border-box;width:var(--lg-sidebar-width,240px);max-height:calc(100svh - 2 * var(--lg-sidebar-inset,0px));border-radius:var(--lg-sidebar-radius,16px);color:var(--lg-foreground);transition:width var(--lg-sidebar-ease), translate var(--lg-sidebar-ease), visibility 0s;outline:none;flex-direction:column;flex:none;font-size:13px;line-height:1.25;display:flex;position:sticky}.lg-sidebar-wrapper>.lg-sidebar>.lg-sidebar-panel.lg-glass{align-self:flex-start;height:100%}.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas] .lg-sidebar-panel{visibility:hidden;transition-delay:0s,0s,.33s}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-panel{width:var(--lg-sidebar-width-icon,50px)}.lg-sidebar[data-mobile],.lg-sidebar[data-mobile][data-state=collapsed][data-collapsible]{z-index:20;width:auto;padding:var(--lg-sidebar-inset,0px);pointer-events:none;justify-content:flex-start;margin:0;transition:none;position:absolute;inset:0}.lg-sidebar[data-mobile][data-side=end],.lg-sidebar[data-mobile][data-state=collapsed][data-collapsible][data-side=end]{justify-content:flex-end}.lg-sidebar[data-mobile] .lg-sidebar-panel.lg-glass{width:min(var(--lg-sidebar-width-mobile,280px), 100%);pointer-events:auto;transition:translate var(--lg-sidebar-ease), visibility 0s}.lg-sidebar[data-mobile][data-state=collapsed] .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0;transition-delay:0s,.35s}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end] .lg-sidebar-panel.lg-glass,.lg-sidebar[data-mobile][data-state=collapsed]:dir(rtl) .lg-sidebar-panel.lg-glass{translate:calc(100% + var(--lg-sidebar-inset,0px)) 0}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end]:dir(rtl) .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0}@supports not selector(:dir(rtl)){.lg-sidebar[data-mobile][data-state=collapsed]:is([dir=rtl],[dir=rtl] *) .lg-sidebar-panel.lg-glass{translate:calc(100% + var(--lg-sidebar-inset,0px)) 0}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end]:is([dir=rtl],[dir=rtl] *) .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0}}.lg-sidebar-scrim{pointer-events:auto;transition:opacity .3s var(--lg-ease);background:#0003;position:absolute;inset:0}.lg-sidebar[data-state=collapsed] .lg-sidebar-scrim{opacity:0;pointer-events:none}.lg-sidebar-header,.lg-sidebar-footer{flex-direction:column;flex:none;gap:8px;padding:10px;display:flex}.lg-sidebar-content{overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:color-mix(in srgb, currentColor 30%, transparent) transparent;flex-direction:column;flex:1;gap:14px;min-height:0;padding:10px;display:flex;overflow:hidden auto}.lg-sidebar-header+.lg-sidebar-content{padding-top:0}.lg-sidebar-panel:has(>.lg-scroll-area[data-bar])>.lg-sidebar-header{z-index:1;position:absolute;inset:0 0 auto}.lg-sidebar-panel:has(>.lg-scroll-area[data-foot])>.lg-sidebar-footer{z-index:1;position:absolute;inset:auto 0 0}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-view>.lg-sidebar-content{flex:none;overflow:visible}.lg-sidebar-panel>.lg-scroll-area[data-bar]>.lg-scroll-view>.lg-sidebar-content{padding-top:0}.lg-sidebar-panel>.lg-scroll-area{border-radius:inherit}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-edge{border-start-start-radius:inherit;border-start-end-radius:inherit;overflow:hidden}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-edge[data-foot]{border-start-start-radius:0;border-start-end-radius:0;border-end-end-radius:inherit;border-end-start-radius:inherit}.lg-sidebar-panel.lg-glass:has(>.lg-scroll-area[data-soften=backdrop]){-webkit-backdrop-filter:none;backdrop-filter:none;background-color:#0000;background-image:none}.lg-sidebar-panel.lg-glass:has(>.lg-scroll-area[data-soften=backdrop]):before{content:"";z-index:-1;border-radius:inherit;background-color:var(--lg-sidebar-glass);background-image:var(--lg-rim,none);-webkit-backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));pointer-events:none;background-size:100% 100%;position:absolute;inset:0}.lg-sidebar-panel>.lg-scroll-area>.lg-scroller{scrollbar-width:thin;scrollbar-color:color-mix(in srgb, currentColor 30%, transparent) transparent}.lg-sidebar[data-collapsible=icon] :is(.lg-sidebar-header,.lg-sidebar-footer,.lg-sidebar-content){transition:padding var(--lg-sidebar-ease)}.lg-sidebar-separator{background:var(--lg-separator);border:0;flex:none;height:1px;margin:0 10px}.lg-sidebar-group{flex-direction:column;flex:none;min-width:0;display:flex;position:relative}.lg-sidebar-group-label{box-sizing:border-box;width:100%;height:24px;color:var(--lg-muted);font:inherit;text-align:start;white-space:nowrap;cursor:default;-webkit-tap-highlight-color:transparent;transition:height var(--lg-sidebar-ease), opacity .2s var(--lg-ease);background:0 0;border:0;border-radius:6px;flex:none;align-items:center;gap:4px;margin:0;padding:0 8px;font-size:11px;font-weight:600;display:flex}.lg-sidebar-group-label>span{text-overflow:ellipsis;flex:1;min-width:0;overflow:hidden}.lg-sidebar-chevron{transition:rotate .25s cubic-bezier(.32, .72, 0, 1), opacity .15s var(--lg-ease);flex:none}.lg-sidebar-chevron:dir(rtl){scale:-1 1}@supports not selector(:dir(rtl)){.lg-sidebar-chevron:is([dir=rtl],[dir=rtl] *){scale:-1 1}}[aria-expanded=true]>.lg-sidebar-chevron{rotate:90deg}[aria-expanded=true]>.lg-sidebar-chevron:dir(rtl){rotate:-90deg}@supports not selector(:dir(rtl)){[aria-expanded=true]>.lg-sidebar-chevron:is([dir=rtl],[dir=rtl] *){rotate:-90deg}}@media (hover:hover) and (pointer:fine){.lg-sidebar-group-label[aria-expanded=true]:not(:hover,:focus-visible)>.lg-sidebar-chevron{opacity:0}}.lg-sidebar-group-action,.lg-sidebar-menu-action,.lg-sidebar-menu-disclosure{width:22px;height:22px;color:var(--lg-muted);font:inherit;cursor:default;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:6px;place-items:center;margin:0;padding:0;display:grid;position:absolute;inset-inline-end:4px}.lg-sidebar-group-action{top:1px}.lg-sidebar-menu-action,.lg-sidebar-menu-disclosure{top:4px}.lg-sidebar-group:has(>.lg-sidebar-group-action)>.lg-sidebar-group-label{padding-inline-end:30px}.lg-sidebar-group-action>svg,.lg-sidebar-menu-action>svg{width:14px;height:14px}@media (hover:hover) and (pointer:fine){.lg-sidebar-group-action:hover,.lg-sidebar-menu-action:hover,.lg-sidebar-menu-disclosure:hover,button.lg-sidebar-group-label:hover{color:var(--lg-foreground)}.lg-sidebar-group-action:hover,.lg-sidebar-menu-action:hover,.lg-sidebar-menu-disclosure:hover{background:var(--lg-highlight)}.lg-sidebar-menu-action[data-hover]{opacity:0}.lg-sidebar-menu-item:hover>.lg-sidebar-menu-action[data-hover],.lg-sidebar-menu-item:focus-within>.lg-sidebar-menu-action[data-hover],.lg-sidebar-menu-action[data-hover][aria-expanded=true]{opacity:1}}.lg-sidebar-collapse{transition:grid-template-rows .35s cubic-bezier(.32, .72, 0, 1), opacity .25s var(--lg-ease), visibility 0s;grid-template-rows:1fr;display:grid}.lg-sidebar-collapse>*{min-height:0;overflow:hidden}.lg-sidebar-collapse[data-lg-collapsed]{opacity:0;visibility:hidden;grid-template-rows:0fr;transition-delay:0s,0s,.35s}.lg-sidebar-panel .lg-sidebar-menu,.lg-sidebar-panel .lg-sidebar-menu-sub{flex-direction:column;gap:2px;min-width:0;margin:0;padding:0;list-style:none;display:flex}.lg-sidebar-panel .lg-sidebar-menu-item,.lg-sidebar-panel .lg-sidebar-menu-sub-item{margin:0;padding:0;list-style:none;position:relative}.lg-sidebar-panel .lg-sidebar-menu-sub{padding:2px 0 0;padding-inline-start:26px}.lg-sidebar-menu-button,.lg-sidebar-menu-sub-button{box-sizing:border-box;width:100%;min-height:30px;color:inherit;font:inherit;text-align:start;cursor:default;-webkit-tap-highlight-color:transparent;transition:width var(--lg-sidebar-ease), padding var(--lg-sidebar-ease);background:0 0;border:0;border-radius:8px;align-items:center;gap:8px;margin:0;padding:4px 8px;font-weight:500;text-decoration:none;display:flex;overflow:hidden}.lg-sidebar-menu-button[data-size=sm],.lg-sidebar-menu-sub-button{min-height:24px;padding-block:2px;font-size:12px}.lg-sidebar-menu-button[data-size=lg]{border-radius:10px;gap:10px;min-height:46px;padding:6px 8px}.lg-sidebar-menu-button>svg,.lg-sidebar-menu-button>img,.lg-sidebar-menu-sub-button>svg,.lg-sidebar-menu-sub-button>img{flex:none}.lg-sidebar-menu-button>svg,.lg-sidebar-menu-sub-button>svg{width:18px;height:18px;color:var(--lg-sidebar-icon,var(--lg-fill))}.lg-sidebar-menu-button>span:last-child,.lg-sidebar-menu-sub-button>span:last-child{text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0;overflow:hidden}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-button{padding-inline-end:30px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-badge)>.lg-sidebar-menu-button{padding-inline-end:38px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-badge):has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-button{padding-inline-end:62px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-badge{inset-inline-end:32px}.lg-sidebar-menu-badge{top:0;height:30px;color:var(--lg-muted);font-variant-numeric:tabular-nums;pointer-events:none;align-items:center;font-size:12px;display:flex;position:absolute;inset-inline-end:10px}@media (hover:hover) and (pointer:fine){.lg-sidebar-menu-button:hover,.lg-sidebar-menu-sub-button:hover{background:var(--lg-highlight)}}.lg-sidebar-menu-button[data-active],.lg-sidebar-menu-sub-button[data-active]{background:var(--lg-sidebar-selection,var(--lg-selection));color:var(--lg-sidebar-selection-foreground,inherit)}.lg-sidebar-menu-button[data-active]>svg,.lg-sidebar-menu-sub-button[data-active]>svg{color:var(--lg-sidebar-selection-foreground,var(--lg-sidebar-icon,var(--lg-fill)))}.lg-sidebar-menu-button[data-active]~.lg-sidebar-menu-badge,.lg-sidebar-menu-button[data-active]~.lg-sidebar-menu-disclosure{color:var(--lg-sidebar-selection-foreground,var(--lg-muted))}.lg-sidebar-menu-button:focus-visible,.lg-sidebar-menu-sub-button:focus-visible,.lg-sidebar-group-label:focus-visible,.lg-sidebar-group-action:focus-visible,.lg-sidebar-menu-action:focus-visible,.lg-sidebar-menu-disclosure:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] :is(.lg-sidebar-header,.lg-sidebar-footer,.lg-sidebar-content){padding-inline:8px;overflow-x:hidden}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-menu-button{width:34px;padding-inline:8px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-menu-button[data-size=lg]{padding-inline:1px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-group-label{opacity:0;pointer-events:none}.lg-sidebar[data-state=collapsed][data-collapsible=icon] :is(.lg-sidebar-group-action,.lg-sidebar-menu-action,.lg-sidebar-menu-badge,.lg-sidebar-menu-disclosure,.lg-sidebar-menu-sub){display:none}.lg-sidebar-tooltip.lg-glass{--lg-blur:12px;z-index:60;color:var(--lg-foreground);white-space:nowrap;pointer-events:none;animation:lg-sidebar-tip .15s var(--lg-ease);border-radius:9px;padding:5px 10px;font-size:12px;font-weight:500;line-height:1.3;position:fixed;translate:0 -50%}@keyframes lg-sidebar-tip{0%{opacity:0}}@media (prefers-reduced-motion:reduce){.lg-sidebar,.lg-sidebar-wrapper>.lg-sidebar-inset,.lg-sidebar-bar,.lg-sidebar-panel.lg-glass,.lg-sidebar[data-mobile] .lg-sidebar-panel.lg-glass,.lg-sidebar-collapse,.lg-sidebar-group-label,.lg-sidebar-menu-button,.lg-sidebar-chevron{transition-duration:0s;transition-delay:0s}.lg-sidebar-wrapper,.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])){transition-duration:0s}}.lg-toolbar{min-width:0;color:var(--lg-foreground);align-items:center;gap:8px;font-size:13px;display:flex}.lg-toolbar-spacer{flex:1}.lg-toolbar-slot{align-items:center;min-width:0;display:flex}.lg-toolbar-slot:has(>.lg-toolbar-title){flex:0 auto}.lg-toolbar-title{flex-direction:column;min-width:0;padding-inline:4px;line-height:1.2;display:flex}.lg-toolbar-title-text,.lg-toolbar-subtitle{text-overflow:ellipsis;white-space:nowrap;overflow:hidden}.lg-toolbar-title-text{font-size:15px;font-weight:600}.lg-toolbar-subtitle{color:var(--lg-muted);font-size:11px;font-weight:400}.lg-toolbar-group.lg-glass{height:36px;box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 2px 8px var(--lg-drop);touch-action:manipulation;will-change:scale, translate;--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;border-radius:18px;flex:none;align-items:center;gap:4px;padding:0 4px;display:flex}.lg-toolbar-group.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-toolbar .lg-input{border-radius:18px;height:36px}.lg-toolbar .lg-input-clear{margin-inline-end:-12px}.lg-toolbar-item{box-sizing:border-box;min-width:36px;height:28px;color:inherit;font:inherit;cursor:default;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;background:0 0;border:0;border-radius:14px;place-items:center;margin:0;padding:0 8px;font-weight:500;text-decoration:none;display:grid}.lg-toolbar-item>svg{width:18px;height:18px}.lg-toolbar-item:only-child{border-radius:18px;height:36px;margin-inline:-4px}.lg-toolbar-item:only-child:not([aria-label]){padding-inline:14px}.lg-toolbar-item[aria-pressed=true],.lg-toolbar-item:is(:active,[data-pressed]):not(:disabled){background-color:var(--lg-selection)}@media (hover:hover) and (pointer:fine){.lg-toolbar-item:hover:not(:disabled){background-image:linear-gradient(var(--lg-hover), var(--lg-hover))}}.lg-toolbar-item:disabled{opacity:.35}.lg-toolbar-item:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-checkbox,.lg-radio input{box-sizing:border-box;background:var(--lg-rail) center / 100% no-repeat;width:20px;height:20px;-webkit-backdrop-filter:blur(8px) saturate(var(--lg-field-saturate));backdrop-filter:blur(8px) saturate(var(--lg-field-saturate));box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 0 0 .5px var(--lg-field-outline);vertical-align:middle;appearance:none;-webkit-tap-highlight-color:transparent;border:0;flex:none;margin:0;transition:background-color .12s,scale .12s}.lg-glass :is(.lg-checkbox,.lg-radio input){-webkit-backdrop-filter:none;backdrop-filter:none}.lg-checkbox{border-radius:6px}.lg-radio input{border-radius:50%}.lg-checkbox:active:not(:disabled),.lg-radio input:active:not(:disabled){scale:.92}.lg-checkbox:is(:checked,:indeterminate),.lg-radio input:checked{background-color:var(--lg-fill);box-shadow:none}.lg-checkbox:checked{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m5.5 10.5 3 3 6-7'/%3E%3C/svg%3E")}.lg-checkbox:indeterminate{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round'%3E%3Cpath d='M5.5 10h9'/%3E%3C/svg%3E")}.lg-radio input:checked{background-image:radial-gradient(circle,#fff 0 3.5px,#0000 4px)}.lg-checkbox:disabled,.lg-radio[data-disabled]{opacity:.4}.lg-checkbox:focus-visible,.lg-radio input:focus-visible{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-radio-group{color:var(--lg-foreground);flex-direction:column;gap:10px;font-size:14px;display:flex}.lg-radio-group[data-orientation=horizontal]{flex-direction:row;gap:16px}.lg-radio{align-items:center;gap:8px;display:inline-flex}.lg-stepper.lg-glass{height:var(--lg-control-size,32px);border-radius:calc(var(--lg-control-size,32px) / 2);color:var(--lg-foreground);align-items:center;display:inline-flex}.lg-stepper button{width:calc(var(--lg-control-size,32px) + 12px);border-radius:inherit;height:100%;color:inherit;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;background:0 0;border:0;place-items:center;margin:0;padding:0;display:grid}.lg-stepper button+button{background:linear-gradient(var(--lg-separator), var(--lg-separator)) left center / 1px 16px no-repeat}.lg-stepper button:is(:active,[data-pressed]):not(:disabled,[aria-disabled=true]){background-color:var(--lg-highlight)}.lg-stepper button:is(:disabled,[aria-disabled=true]){color:var(--lg-muted);cursor:default}.lg-stepper-value{clip-path:inset(50%);white-space:nowrap;width:1px;height:1px;position:absolute;overflow:hidden}.lg-stepper button:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-stepper svg,.lg-select svg{fill:none;stroke:currentColor;stroke-width:1.8px;stroke-linecap:round;stroke-linejoin:round;width:16px;height:16px}.lg-select.lg-glass{height:var(--lg-control-size,40px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;align-items:center;transition:background-color .2s;display:inline-flex;position:relative}.lg-select.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-select select{height:100%;padding:0 36px 0 var(--lg-control-pad,16px);border-radius:inherit;color:inherit;font:inherit;font-size:var(--lg-control-font,14px);cursor:pointer;appearance:none;background:0 0;border:0;outline:0;margin:0}.lg-select svg{color:var(--lg-muted);pointer-events:none;position:absolute;right:12px}@supports (-webkit-touch-callout:none){.lg-input input,.lg-select select{font-size:max(16px, var(--lg-control-font,14px))}}.lg-select:has(select:focus-visible){outline:2px solid var(--lg-ring);outline-offset:2px}.lg-select[data-disabled]{opacity:.4}.lg-progress{background:var(--lg-rail);border-radius:3px;width:100%;max-width:360px;height:6px;overflow:hidden}.lg-progress-fill{border-radius:inherit;background:var(--lg-fill);width:100%;height:100%;transform:translateX(calc((var(--lg-progress,0) - 1) * 100%));transition:transform .2s var(--lg-ease);display:block}.lg-progress:dir(rtl) .lg-progress-fill{transform:translateX(calc((1 - var(--lg-progress,0)) * 100%))}@supports not selector(:dir(rtl)){.lg-progress:is([dir=rtl],[dir=rtl] *) .lg-progress-fill{transform:translateX(calc((1 - var(--lg-progress,0)) * 100%))}}.lg-progress[data-indeterminate] .lg-progress-fill{width:40%;animation:1.4s ease-in-out infinite lg-progress;transform:none}@keyframes lg-progress{0%{translate:-100%}to{translate:250%}}@media (prefers-reduced-motion:reduce){.lg-progress[data-indeterminate] .lg-progress-fill{width:100%;animation:2s ease-in-out infinite alternate lg-progress-pulse}}@keyframes lg-progress-pulse{0%{opacity:.35}to{opacity:1}}.lg-spinner{width:var(--lg-spinner-size,20px);height:var(--lg-spinner-size,20px);vertical-align:middle;flex:none;display:inline-block;position:relative}.lg-spinner[data-size=sm]{--lg-spinner-size:16px}.lg-spinner[data-size=md]{--lg-spinner-size:20px}.lg-spinner[data-size=lg]{--lg-spinner-size:32px}.lg-spinner>span{opacity:.05;transform-origin:50% 166.667%;background:currentColor;border-radius:999px;width:12.5%;height:30%;animation:.8s linear infinite lg-spinner;position:absolute;top:0;left:43.75%}.lg-spinner>span:first-child{animation-delay:-.8s}.lg-spinner>span:nth-child(2){animation-delay:-.7s;transform:rotate(45deg)}.lg-spinner>span:nth-child(3){animation-delay:-.6s;transform:rotate(90deg)}.lg-spinner>span:nth-child(4){animation-delay:-.5s;transform:rotate(135deg)}.lg-spinner>span:nth-child(5){animation-delay:-.4s;transform:rotate(180deg)}.lg-spinner>span:nth-child(6){animation-delay:-.3s;transform:rotate(225deg)}.lg-spinner>span:nth-child(7){animation-delay:-.2s;transform:rotate(270deg)}.lg-spinner>span:nth-child(8){animation-delay:-.1s;transform:rotate(315deg)}@keyframes lg-spinner{0%{opacity:.05}12.5%{opacity:.6}to{opacity:.05}}@media (forced-colors:active){.lg-checkbox,.lg-radio input{appearance:auto;box-shadow:none;background:0 0}.lg-progress{forced-color-adjust:none;background:canvas;border:1px solid canvastext}.lg-combobox-card{background:canvas;border:1px solid canvastext}.lg-combobox-option[data-active]{forced-color-adjust:none;color:highlighttext;background:highlight}.lg-progress-fill{background:highlight}.lg-switch,.lg-slider,.lg-segmented,.lg-tab-bar{forced-color-adjust:none}.lg-switch,.lg-segmented,.lg-tab-bar{outline:1px solid buttontext}.lg-switch:focus-visible{outline:2px solid highlight}.lg-tab:focus-visible,.lg-slider:has(input:focus-visible) .lg-slider-thumb{outline-color:highlight}}.lg-glass.lg-glass[data-within]{--lg-glass:var(--lg-within);--lg-glass-active:var(--lg-within-active);-webkit-backdrop-filter:none;backdrop-filter:none}.lg-segmented>.lg-tab-bar-glass[data-within]{background-image:var(--lg-rim,none)}`;
function it(...r) {
  return r.filter(Boolean).join(" ");
}
const yr = typeof document > "u" ? N.useEffect : N.useLayoutEffect, ln = /* @__PURE__ */ new Set();
let af = -1 / 0;
const Tx = () => ln.size > 0 && Hd(af, 250);
function Hd(r, o) {
  const s = Date.now() - r;
  return s >= 0 && s < o;
}
let Es = 0, Ld = 0;
function _x(r, o) {
  const s = r.value - r.target, c = r.velocity, u = r.damping / 2, f = u * u - r.stiffness;
  if (Math.abs(f) < 1e-4) {
    const m = Math.exp(-u * o), v = c + u * s;
    r.value = r.target + m * (s + v * o), r.velocity = m * (c - u * v * o);
  } else if (f > 0) {
    const m = Math.sqrt(f), v = -u + m, h = -u - m, y = (c - h * s) / (v - h), w = s - y;
    r.value = r.target + y * Math.exp(v * o) + w * Math.exp(h * o), r.velocity = y * v * Math.exp(v * o) + w * h * Math.exp(h * o);
  } else {
    const m = Math.sqrt(-f), v = Math.exp(-u * o), h = Math.cos(m * o), y = Math.sin(m * o);
    r.value = r.target + v * (s * h + (c + u * s) / m * y), r.velocity = v * (c * h - (u * c + r.stiffness * s) / m * y);
  }
}
function Bm(r) {
  Es = 0, af = Date.now();
  const o = Math.min(0.1, Math.max(0, (r - Ld) / 1e3));
  Ld = r;
  for (const s of ln)
    _x(s, o), Math.abs(s.value - s.target) < 1e-4 && Math.abs(s.velocity) < 1e-3 && (s.value = s.target, s.velocity = 0, ln.delete(s)), s.paint(s.value);
  ln.size && (Es = requestAnimationFrame(Bm));
}
function Mx() {
  return matchMedia("(prefers-reduced-motion: reduce)").matches;
}
function Ft(r, o, s, c) {
  const u = {
    value: r,
    target: r,
    velocity: 0,
    stiffness: o,
    damping: s,
    paint: c
  };
  return {
    paint: () => c(u.value),
    set(f, m = !1, v) {
      if (u.target = f, v !== void 0 && (u.velocity = v), m || document.hidden || Mx()) {
        u.value = f, u.velocity = 0, ln.delete(u), c(f);
        return;
      }
      ln.add(u), af = Date.now(), Es || (Ld = Number(document.timeline?.currentTime ?? performance.now()), Es = requestAnimationFrame(Bm));
    },
    tune(f, m) {
      u.stiffness = f, u.damping = m;
    },
    stop: () => {
      ln.delete(u);
    }
  };
}
const zx = "http://www.w3.org/2000/svg";
let ir;
function je(r, o) {
  const s = document.createElementNS(zx, r);
  for (const [c, u] of Object.entries(o)) s.setAttribute(c, String(u));
  return s;
}
function wr() {
  if (ir?.isConnected) return ir;
  const r = je("svg", {
    width: 0,
    height: 0,
    "aria-hidden": "true"
  });
  return r.style.cssText = "position:absolute;pointer-events:none", ir = je("defs", {}), r.append(ir), document.body.append(r), ir;
}
const Nx = {
  angle: 45,
  glow: 0.4,
  spread: 0.5,
  glowPower: 1.5,
  edge: 0.5,
  edgeWidth: 2,
  edgePower: 1.5
}, Ax = {
  angle: 30,
  glow: 0.4,
  spread: 0.5,
  glowPower: 2,
  edge: 0.5,
  edgeWidth: 1.5,
  edgePower: 1
}, Jt = (r, o, s) => Math.min(s, Math.max(o, r)), Rx = (r) => Math.tanh(1.7724538509 * r);
function Cx(r, o, s, c, u) {
  const f = Math.max(r, o), m = r / f, v = o / f, h = f * (m ** c + v ** c) ** (1 / c), y = m ** (c - 1), w = v ** (c - 1), p = Math.hypot(y, w), x = p / (h / f) ** (c - 1), S = s - h, E = S > 0 ? x + (1 - x) * S / s : x;
  u.distance = -Math.min(s, S / E), u.x = y / p, u.y = w / p;
}
function js(r, o, s, c, u, f, m) {
  const v = Math.abs(r) - s + u, h = Math.abs(o) - c + u;
  if (v > 0 && h > 0)
    if (f === 2 || u <= 0) {
      const y = Math.hypot(v, h);
      m.distance = y - u, m.x = v / y, m.y = h / y;
    } else Cx(v, h, u, f, m);
  else v > h ? (m.distance = v - u, m.x = 1, m.y = 0) : (m.distance = h - u, m.x = 0, m.y = 1);
}
const Fp = {
  distance: 0,
  x: 0,
  y: 0
};
function yd(r, o, s, c, u, f = 2) {
  if (f !== 2)
    return js(r, o, s, c, u, f, Fp), Fp.distance;
  const m = Math.abs(r) - s + u, v = Math.abs(o) - c + u;
  return Math.hypot(Math.max(m, 0), Math.max(v, 0)) + Math.min(Math.max(m, v), 0) - u;
}
function jx({ width: r, height: o, radius: s, exponent: c = 2 }) {
  let u = "";
  return [
    [
      r - s,
      s,
      1,
      -1
    ],
    [
      r - s,
      o - s,
      1,
      1
    ],
    [
      s,
      o - s,
      -1,
      1
    ],
    [
      s,
      s,
      -1,
      -1
    ]
  ].forEach(([f, m, v, h], y) => {
    for (let w = 0; w <= 32; w++) {
      const p = (y % 2 ? w : 32 - w) / 32 * (Math.PI / 2), [x, S] = [Math.cos(p) ** (2 / c), Math.sin(p) ** (2 / c)];
      u += `${u ? "L" : "M"}${(f + v * s * x).toFixed(2)} ${(m + h * s * S).toFixed(2)}`;
    }
  }), `${u}Z`;
}
function Wp(r, o) {
  const s = (o * o + r * r) / (2 * r);
  let c = 0;
  for (let f = 0; f <= 200; f++) {
    const m = f / 200 * o, v = m / Math.sqrt(s * s - m * m);
    c += f === 0 || f === 200 ? v / 2 : v;
  }
  const u = c / 200;
  return {
    radius: s,
    scale: u > 0 ? 0.5 / u : 1
  };
}
const Ip = (r, { radius: o, scale: s }) => {
  const c = Math.min(r, 0.999 * o);
  return c / Math.sqrt(o * o - c * c) * s;
}, ls = (() => {
  const r = /* @__PURE__ */ new Float32Array(256);
  let o = 0;
  for (let s = 0; s < r.length; s++) {
    const c = Math.max(4e-3, s / (r.length - 1)), u = (1 - (1 - c) ** 4) ** 0.25, f = Math.atan((1 - c) ** 3 / u ** 3), m = Math.asin(Math.sin(f) / 1.5);
    r[s] = Math.tan(f - m) * (0.6 + u), o = Math.max(o, r[s]);
  }
  return r.map((s) => s / o);
})();
function Ox(r) {
  const o = Jt(r, 0, 1) * (ls.length - 1), s = Math.floor(o), c = ls[s];
  return c + (ls[Math.min(s + 1, ls.length - 1)] - c) * (o - s);
}
function Os({ width: r, height: o }, s) {
  const c = s.depth * (s.relative ? Math.min(r, o) : 1);
  return s.maxDepth === void 0 ? c : Math.min(c, s.maxDepth);
}
function km(r, o) {
  const s = r.width / 2, c = r.height / 2, u = Jt(r.radius, 0, Math.min(s, c)), f = r.exponent ?? 2, m = Os(r, o);
  if (o.bezel) {
    const L = Jt(Math.max(u, m), 0, Math.min(s, c));
    return (V, $, O) => {
      if (O.edge = yd(V, $, s, c, u, f), O.x = O.y = O.amount = 0, O.edge >= 0 || m <= 0 || -O.edge >= m) return;
      const U = Math.abs(V) - s + L, C = Math.abs($) - c + L;
      if (U > 0 && C > 0) {
        const _ = Math.max(U, C), j = f === 2 ? U : (U / _) ** (f - 1), J = f === 2 ? C : (C / _) ** (f - 1), Y = Math.hypot(j, J);
        O.x = Math.sign(V) * j / Y, O.y = Math.sign($) * J / Y;
      } else U > C ? O.x = Math.sign(V) : O.y = Math.sign($);
      O.amount = Ox(-O.edge / m);
    };
  }
  const v = o.dome * (o.relative ? Math.min(r.width, r.height) : 1), { splay: h } = o, y = Math.max(0, s - m), w = Math.max(0, c - m), p = Jt(u, 0, Math.min(y, w)), x = m > 0 ? 1 / (m * Math.SQRT2) : 1e6, S = Math.max(0.01, Math.min(v, Math.min(s, c) - 1)), E = v > 0 ? Wp(S, s) : null, R = v > 0 ? Wp(S, c) : null, z = 0.5 * Math.min(s, c);
  return (L, V, $) => {
    if ($.edge = yd(L, V, s, c, u, f), $.x = $.y = $.amount = 0, $.edge >= 0) return;
    const O = Math.abs(L), U = Math.abs(V);
    let C = E ? Math.sign(L) * Ip(O, E) : Jt(L / s, -1, 1), _ = R ? Math.sign(V) * Ip(U, R) : Jt(V / c, -1, 1);
    if (h < 1 && z > 0) {
      const j = Math.max(0, 1 - (c - U) / z) * (1 - h), J = Math.max(0, 1 - (s - O) / z) * (1 - h);
      if (j > 1e-3 || J > 1e-3) {
        const Y = Math.hypot(C, _);
        C *= 1 - j, _ *= 1 - J;
        const le = Math.hypot(C, _);
        le > 1e-3 && (C *= Y / le, _ *= Y / le);
      }
    }
    $.x = C, $.y = _, $.amount = 0.5 * (1 + Rx(yd(L, V, y, w, p, f) * x));
  };
}
const qm = ({ edge: r, amount: o }) => Math.min(1, o * 20, -r);
function Dx(r, o, s, c) {
  const { width: u, height: f } = r, m = u / 2, v = f / 2, h = Math.max(1, Math.round(u * c)), y = Math.max(1, Math.round(f * c)), w = new Uint8ClampedArray(h * y * 4), p = new Uint8ClampedArray(h * y * 4), x = new Uint8ClampedArray(h * y * 4), S = new Uint8ClampedArray(h * y * 4), E = (U, C, _, j = 255) => {
    U[C] = U[C + 1] = U[C + 2] = _, U[C + 3] = j;
  }, R = km(r, o), z = {
    edge: 0,
    x: 0,
    y: 0,
    amount: 0
  }, L = Math.cos(s.angle * Math.PI / 180), V = Math.sin(s.angle * Math.PI / 180), $ = (1 - s.spread) * Math.SQRT2, O = s.spread * Math.SQRT2;
  for (let U = 0; U < y; U++) for (let C = 0; C < h; C++) {
    const _ = (U * h + C) * 4, j = (C + 0.5) / h * u - m, J = (U + 0.5) / y * f - v;
    R(j, J, z);
    const { edge: Y, amount: le } = z, P = Math.round(255 * Jt(-Y, 0, 1));
    if (Y >= 0) {
      E(S, _, 0, P), E(w, _, 128), E(p, _, 128), E(x, _, 128, 0);
      continue;
    }
    E(S, _, Math.round(255 * le), P), E(w, _, Math.round((0.5 - 0.5 * z.x * le) * 255)), E(p, _, Math.round((0.5 - 0.5 * z.y * le) * 255));
    const de = Math.abs(Jt(j / m, -1, 1) * L + Jt(J / v, -1, 1) * V), me = O > 1e-3 ? s.glow * Jt((de - $) / O, 0, 1) ** s.glowPower * le : 0, se = s.edge * Math.max(0, 1 + Y / s.edgeWidth) * de ** s.edgePower, ne = Math.min(1, me + se);
    E(x, _, Math.round(127 * ne + 128), Math.round(255 * qm(z)));
  }
  return {
    columns: h,
    rows: y,
    across: w,
    down: p,
    light: x,
    shape: S
  };
}
function Ux(r, o, s) {
  const { width: c, height: u } = r, f = Math.max(1, Math.round(c * s)), m = Math.max(1, Math.round(u * s)), v = new Float32Array(f * m * 4), h = km(r, o), y = {
    edge: 0,
    x: 0,
    y: 0,
    amount: 0
  };
  for (let w = 0; w < m; w++) for (let p = 0; p < f; p++) {
    if (h((p + 0.5) / f * c - c / 2, (w + 0.5) / m * u - u / 2, y), y.edge >= 0) continue;
    const x = (w * f + p) * 4;
    v[x] = y.x * y.amount, v[x + 1] = y.y * y.amount, v[x + 2] = Math.max(0, qm(y)), v[x + 3] = Jt(-y.edge, 0, 1);
  }
  return {
    columns: f,
    rows: m,
    data: v
  };
}
const Pp = /* @__PURE__ */ new Map();
function Hx(r, o) {
  const s = Pp.get(r);
  if (s) return s;
  const c = o(), u = document.createElement("canvas");
  u.width = c.columns, u.height = c.rows;
  const f = u.getContext("2d", { willReadFrequently: !0 });
  if (!f) return null;
  const m = f.createImageData(c.columns, c.rows), v = (y) => (m.data.set(y), f.putImageData(m, 0, 0), u.toDataURL()), h = {
    across: v(c.across),
    down: v(c.down),
    light: v(c.light),
    shape: v(c.shape)
  };
  return Pp.set(r, h), h;
}
const Ds = () => /AppleWebKit\//.test(navigator.userAgent) && !/Chrom(?:e|ium)\//.test(navigator.userAgent), Ts = [
  "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0",
  "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0",
  "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0"
], Pn = (r, o, s) => je("feColorMatrix", {
  in: r,
  type: "matrix",
  values: o,
  result: s
}), _s = (r, o, s, c, u) => je("feComposite", {
  in: r,
  in2: o,
  operator: "arithmetic",
  k2: s,
  k3: c,
  result: u
});
function Lx(r) {
  return [
    ...Ts.map((o, s) => Pn(`ray-${r}-${s}`, `${o}  0 0 0 0.3333 0`, `light-${r}-${s}`)),
    _s(`light-${r}-0`, `light-${r}-1`, 1, 1, `light-${r}-01`),
    _s(`light-${r}-01`, `light-${r}-2`, 1, 1, `spread-${r}`),
    Pn(`spread-${r}`, "3 0 0 0 0  0 3 0 0 0  0 0 3 0 0  0 0 0 1 0", `bent-${r}`)
  ];
}
function Bx(r, o) {
  const s = o === "light" ? 1 : 0, c = [], u = (v) => [
    0,
    1,
    2
  ].map((h) => h === v ? `${[
    0,
    1,
    2
  ].map((y) => y === v ? s ? -1 : 1 : 0).join(" ")} 0 ${s}` : "0 0 0 0 0").join("  ") + "  0 0 0 1 0";
  Ts.forEach((v, h) => {
    const y = `ray-${r}-${h}`;
    c.push(Pn(y, "0 0 0 1 0  0 0 0 1 0  0 0 0 1 0  0 0 0 0 1", `cover-${r}-${h}`), Pn(y, "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0", `covers-${r}-${h}`), Pn(y, u(h), `inks-${r}-${h}`));
  }), c.push(je("feBlend", {
    in: `cover-${r}-0`,
    in2: `cover-${r}-1`,
    mode: "lighten",
    result: `most-${r}-01`
  }), je("feBlend", {
    in: `most-${r}-01`,
    in2: `cover-${r}-2`,
    mode: "lighten",
    result: `most-${r}`
  }), Pn(`most-${r}`, `0 0 0 0 ${s}  0 0 0 0 ${s}  0 0 0 0 ${s}  1 0 0 0 0`, `inked-${r}`));
  let f = `inked-${r}`;
  Ts.forEach((v, h) => {
    const [y, w] = s ? [`covers-${r}-${h}`, `inks-${r}-${h}`] : [`inks-${r}-${h}`, `covers-${r}-${h}`];
    c.push(_s(f, y, h === 0 ? 0.5 : 1, 0.5, `inked-${r}-${h}a`), _s(`inked-${r}-${h}a`, w, 1, -0.5, `inked-${r}-${h}b`)), f = `inked-${r}-${h}b`;
  });
  const m = je("feComponentTransfer", {
    in: f,
    result: `bent-${r}`
  });
  return m.append(je("feFuncA", {
    type: "linear",
    slope: 2,
    intercept: 0
  })), c.push(m), c;
}
function nf(r, o, s) {
  const c = o ? "objectBoundingBox" : "userSpaceOnUse", u = je("filter", {
    filterUnits: c,
    primitiveUnits: c,
    "color-interpolation-filters": "sRGB"
  });
  if (o) for (const [v, h] of Object.entries({
    x: 0,
    y: 0,
    width: 1,
    height: 1
  })) u.setAttribute(v, String(h));
  const f = r.length === 1, m = r.map(({ maps: v, shine: h, blur: y, ink: w }, p) => {
    const x = (O) => f ? O : `${O}-${p}`, S = (O, U) => je("feImage", {
      href: O,
      preserveAspectRatio: "none",
      result: U
    }), E = [
      S(v.across, `across-${p}`),
      S(v.down, `down-${p}`),
      S(v.light, x("raw")),
      je("feFlood", {
        "flood-color": "rgb(128, 128, 128)",
        result: `neutral-${p}`
      })
    ];
    s && E.push(S(v.shape, x("shape"))), u.append(...E);
    for (const O of ["across", "down"]) {
      const U = je("feComponentTransfer", {
        in: `${O}-grey-${p}`,
        result: `${O}-pull-${p}`
      });
      U.append(je("feFuncA", {
        type: "linear",
        slope: 0,
        intercept: 0.5
      })), u.append(je("feComposite", {
        in: `${O}-${p}`,
        in2: `neutral-${p}`,
        operator: "over",
        result: `${O}-grey-${p}`
      }), U);
    }
    const R = Ts.map((O, U) => {
      const C = je("feDisplacementMap", {
        in: "SourceGraphic",
        in2: `across-pull-${p}`,
        xChannelSelector: "R",
        yChannelSelector: "A",
        result: `across-${p}-${U}`
      }), _ = je("feDisplacementMap", {
        in: `across-${p}-${U}`,
        in2: `down-pull-${p}`,
        xChannelSelector: "A",
        yChannelSelector: "R",
        result: `ray-${p}-${U}`
      });
      return E.push(C), u.append(C, _), [C, _];
    });
    u.append(...w ? Bx(p, w) : Lx(p));
    let z;
    if (y) {
      z = je("feGaussianBlur", {
        in: `bent-${p}`,
        result: `soft-${p}`
      });
      const O = S(v.shape, `weight-${p}`);
      E.push(O), u.append(O, je("feColorMatrix", {
        in: `weight-${p}`,
        type: "matrix",
        values: "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0",
        result: `bends-${p}`
      }), z, je("feComposite", {
        in: `soft-${p}`,
        in2: `bends-${p}`,
        operator: "in",
        result: `soft-in-${p}`
      }), je("feComposite", {
        in: `bent-${p}`,
        in2: `bends-${p}`,
        operator: "out",
        result: `sharp-${p}`
      }), je("feComposite", {
        in: `soft-in-${p}`,
        in2: `sharp-${p}`,
        operator: "arithmetic",
        k2: 1,
        k3: 1,
        result: `softened-${p}`
      }));
    }
    const L = y ? `softened-${p}` : `bent-${p}`;
    let V = L, $;
    if (h > 0) {
      const O = `0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 1 0 ${-0.5019607843137255}`, U = je("feComposite", {
        in: `glint-${p}`,
        in2: L,
        operator: "arithmetic",
        k2: h,
        k3: 1,
        result: `lit-${p}`
      });
      u.append(je("feColorMatrix", {
        in: x("raw"),
        type: "matrix",
        values: O,
        result: `glint-${p}`
      }), U), $ = (C) => U.setAttribute("k2", String(h * C)), V = `lit-${p}`;
    } else if (h < 0) {
      const O = (C) => {
        const _ = `0 0 ${C} 0 ${1 - 128 * C / 255}`;
        return `${_}  ${_}  ${_}  0 0 0 0 1`;
      }, U = je("feColorMatrix", {
        in: x("raw"),
        type: "matrix",
        values: O(h),
        result: `shade-${p}`
      });
      u.append(U, je("feComposite", {
        in: `shade-${p}`,
        in2: L,
        operator: "arithmetic",
        k1: 1,
        result: `lit-${p}`
      })), $ = (C) => U.setAttribute("values", O(h * C)), V = `lit-${p}`;
    }
    return u.append(je("feComposite", {
      in: V,
      in2: x("raw"),
      operator: "in",
      result: x("inside")
    })), {
      boxed: E,
      rays: R,
      soften: z,
      light: $
    };
  });
  if (!f) for (const v of [
    "raw",
    "inside",
    ...s ? ["shape"] : []
  ]) {
    const h = je("feMerge", { result: v });
    r.forEach((y, w) => h.append(je("feMergeNode", { in: `${v}-${w}` }))), u.append(h);
  }
  return u.append(je("feComposite", {
    in: "SourceGraphic",
    in2: "raw",
    operator: "out",
    result: "outside"
  }), je("feComposite", {
    in: "inside",
    in2: "outside",
    operator: "arithmetic",
    k2: 1,
    k3: 1,
    result: "seen"
  })), s && u.append(je("feComposite", {
    in: "seen",
    in2: "shape",
    operator: "in"
  })), {
    filter: u,
    parts: m
  };
}
function rf(r, o, s, c, u) {
  if (!u) for (const [f, m] of Object.entries({
    x: 0,
    y: 0,
    width: s,
    height: c
  })) r.filter.setAttribute(f, String(m));
  o.forEach((f, m) => {
    const v = r.parts[m], h = [
      1 + 0.2 * f.dispersion,
      1 + 0.1 * f.dispersion,
      1
    ];
    v.rays.forEach(([p, x], S) => {
      p.setAttribute("scale", String((u ? f.reach / s : f.reach) * h[S])), x.setAttribute("scale", String((u ? f.reach / c : f.reach) * h[S]));
    });
    const y = Math.max(f.blur, 0.01);
    v.soften?.setAttribute("stdDeviation", u ? `${y / s} ${y / c}` : String(y)), v.light?.(f.light ?? 1);
    const w = u ? {
      x: f.x / s,
      y: f.y / c,
      width: f.width / s,
      height: f.height / c
    } : {
      x: f.x,
      y: f.y,
      width: f.width,
      height: f.height
    };
    for (const p of v.boxed) for (const [x, S] of Object.entries(w)) p.setAttribute(x, String(S));
  });
}
const kx = /* @__PURE__ */ new Map([
  ["round", 1],
  ["squircle", 2],
  ["square", 1 / 0],
  ["bevel", 0],
  ["scoop", -1],
  ["notch", -1 / 0]
]);
function qx(r) {
  const o = r.getPropertyValue("corner-top-left-shape").trim(), s = kx.get(o);
  if (s !== void 0) return s;
  const c = /^superellipse\(\s*(.+?)\s*\)$/.exec(o)?.[1];
  if (!c) return 1;
  if (c.endsWith("infinity")) return c.startsWith("-") ? -1 / 0 : 1 / 0;
  const u = parseFloat(c);
  return Number.isFinite(u) ? u : 1;
}
const Gx = 10;
function nn(r, o = getComputedStyle(r)) {
  const s = r.offsetWidth, c = r.offsetHeight;
  if (!s || !c) return null;
  const u = o.borderTopLeftRadius, f = qx(o), m = f >= Gx ? 0 : Math.min(s / 2, c / 2, u.endsWith("%") ? Math.min(s, c) * parseFloat(u) / 100 : parseFloat(u) || 0);
  return f > 1 && m > 0 ? {
    width: s,
    height: c,
    radius: m,
    exponent: 2 ** f
  } : {
    width: s,
    height: c,
    radius: m
  };
}
const Bd = "data-glisse-refraction", Nl = (r) => r.closest(`[${Bd}]`)?.getAttribute(Bd) === "off";
function of(r, o, s) {
  const c = parseFloat(r.getPropertyValue("--lg-lens-shine")) || 0, u = s.strengthProperty ? parseFloat(r.getPropertyValue(s.strengthProperty)) : NaN, f = c > 0 ? s.darkStrength ?? s.strength : s.strength, m = Number.isFinite(u) ? u : f, v = s.dispersionProperty ? parseFloat(r.getPropertyValue(s.dispersionProperty)) : NaN, h = Number.isFinite(v) ? Math.max(0, v) : s.dispersion;
  return {
    reach: m * (s.bezel ? Os(o, s) : Math.min(o.width, o.height)),
    dispersion: h,
    page: c
  };
}
function sf(r, o, s = r) {
  const c = getComputedStyle(r), u = s === r ? nn(r, c) : nn(s);
  if (!u) return null;
  const { width: f, height: m, radius: v } = u, { reach: h, dispersion: y, page: w } = of(c, u, o), p = !Nl(r), x = p ? h : 0, S = o.paintsLight ? 0 : o.shine === void 0 ? w : Math.sign(w) * o.shine, E = Math.min(devicePixelRatio || 1, 2), R = w < 0 && !o.paintsLight ? Ax : Nx, z = o.edgeWidth === void 0 ? R : {
    ...R,
    edgeWidth: o.edgeWidth
  }, L = [
    f,
    m,
    v,
    u.exponent ?? 2,
    E,
    JSON.stringify(z),
    JSON.stringify(o)
  ].join("|"), V = Hx(L, () => Dx(u, o, z, E)), $ = p ? o.blur ?? 0 : 0, O = o.ink ? w < 0 ? "light" : "dark" : void 0;
  return V ? {
    maps: V,
    key: `${L}|${S}|${O}`,
    shine: S,
    ink: O,
    blur: $,
    reach: x,
    dispersion: y,
    width: f,
    height: m
  } : null;
}
const xd = /* @__PURE__ */ new Map();
let Gm = 0;
function wd(r) {
  const { content: o } = r, s = o.getBoundingClientRect(), c = o.offsetWidth ?? (o.clientWidth || s.width), u = o.offsetHeight ?? (o.clientHeight || s.height), f = [];
  if (c && u) {
    const p = s.width / c || 1;
    for (const x of r.members) {
      const S = x.glass.getBoundingClientRect();
      if (!x.fit || !S.width || !S.height) continue;
      const E = S.width / p, R = S.height / p, z = x.fit.reach * (Math.min(E, R) / Math.min(x.fit.width, x.fit.height)) * x.amount, { dispersion: L } = x.fit, V = x.fit.blur * x.amount, $ = x.options.lightLifts ? x.amount : 1;
      x.placed = {
        x: (S.left - s.left) / p,
        y: (S.top - s.top) / p,
        width: E,
        height: R,
        reach: z,
        dispersion: L,
        blur: V,
        light: $
      }, f.push(x);
    }
  }
  if (!f.length) {
    r.placed = "", o.style.removeProperty("filter"), r.standIn && o.style.removeProperty("visibility"), r.standIn = !1;
    return;
  }
  const m = Ds(), v = f.some((p) => p.replaces);
  r.standIn = v;
  const h = f.map((p) => p.fit.key).join(`
`) + (v ? `
stand-in` : "");
  (h !== r.built || !r.graph) && (r.graph?.filter.remove(), r.graph = nf(f.map((p) => p.fit), m, v), wr().append(r.graph.filter), r.built = h, r.placed = "");
  const y = f.map((p) => p.placed), w = [
    c,
    u,
    ...y.flatMap(({ x: p, y: x, width: S, height: E, reach: R, dispersion: z, blur: L, light: V = 1 }) => [
      p,
      x,
      S,
      E,
      R,
      z,
      L,
      V
    ])
  ].map((p) => p.toFixed(2)).join(" ");
  if (w !== r.placed) {
    r.placed = w, rf(r.graph, y, c, u, m), r.graph.filter.id = `${r.name}-${++r.version}`, o.style.filter = `url("#${r.graph.filter.id}")`;
    for (const p of f) {
      if (!p.replaces) continue;
      o.style.visibility = "visible";
      const { x, y: S, width: E, height: R } = p.placed, z = p.replaces.getBoundingClientRect(), L = s.width / c || 1;
      hr(p.replaces, {
        image: `url("${p.fit.maps.shape}"), linear-gradient(#000, #000)`,
        position: `${x + (s.left - z.left) / L}px ${S + (s.top - z.top) / L}px, 0 0`,
        size: `${E}px ${R}px, 100% 100%`
      });
    }
  }
}
function xr(r) {
  if ("requestIdleCallback" in window) {
    const s = requestIdleCallback(r, { timeout: 500 });
    return () => cancelIdleCallback(s);
  }
  const o = setTimeout(r, 50);
  return () => clearTimeout(o);
}
let Ym = -1 / 0, dr = !1, em = !1;
const kd = /* @__PURE__ */ new Set(), ms = /* @__PURE__ */ new Set(), tm = () => {
  Ym = Date.now();
}, Xm = () => {
  if (em) return;
  em = !0;
  const r = {
    capture: !0,
    passive: !0
  };
  for (const s of [
    "pointerdown",
    "pointerup",
    "keydown"
  ]) window.addEventListener(s, tm, r);
  window.addEventListener("pointerdown", () => {
    dr = !0;
    for (const s of [...kd]) s();
  }, r);
  const o = () => {
    if (dr) {
      dr = !1;
      for (const s of [...ms]) s();
    }
  };
  for (const s of [
    "pointerup",
    "pointercancel",
    "blur"
  ]) window.addEventListener(s, o, r);
  window.addEventListener("pointermove", (s) => {
    s.buttons ? (dr = !0, tm()) : o();
  }, r);
};
function Yx(r) {
  return Xm(), kd.add(r), () => {
    kd.delete(r);
  };
}
const Xx = 600, Vx = 4e3;
function $x(r) {
  Xm();
  let o = Date.now(), s = () => {
  }, c = 0;
  const u = () => {
    if (dr) {
      const f = () => {
        ms.delete(f), o = Date.now(), u();
      };
      ms.add(f), s = () => {
        ms.delete(f);
      };
      return;
    }
    if ((Hd(Ym, Xx) || Tx()) && Hd(o, Vx)) {
      c = window.setTimeout(u, 100);
      return;
    }
    s = xr(r);
  };
  return u(), () => {
    clearTimeout(c), s();
  };
}
function Qx(r) {
  let o = () => {
  };
  const s = () => {
    document.hidden || (document.removeEventListener("visibilitychange", s), o = xr(r));
  };
  return document.addEventListener("visibilitychange", s), s(), () => {
    document.removeEventListener("visibilitychange", s), o();
  };
}
const oi = () => document.hidden || matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more), (prefers-reduced-motion: reduce)").matches, rn = (r) => !r.getClientRects().length, Zx = (r) => {
  const o = getComputedStyle(r), s = (c) => parseFloat(o[`border${c}Width`]) || 0;
  return `position:absolute;inset:${-s("Top")}px auto auto ${-s("Left")}px;box-sizing:border-box;width:calc(100% + ${s("Left") + s("Right")}px);height:calc(100% + ${s("Top") + s("Bottom")}px);margin:0;opacity:0.01;pointer-events:none`;
}, Kx = [
  "data-testid",
  "data-test-id",
  "data-test",
  "data-cy",
  "data-qa"
];
function cf(r) {
  const o = r.cloneNode(!0);
  for (const s of [o, ...o.querySelectorAll("*")]) for (const c of [
    "id",
    "role",
    "name",
    ...Kx
  ]) s.removeAttribute(c);
  return o.inert = !0, o.setAttribute("aria-hidden", "true"), o.style.cssText += `;${Zx(r)}`, r.append(o), o;
}
function Jx(r, o) {
  let s = 0;
  const c = Qx(() => {
    if (o() || oi()) return;
    s = 4, r(0.02);
    const u = () => {
      if (s) {
        if (--s) return void requestAnimationFrame(u);
        o() || r(0);
      }
    };
    requestAnimationFrame(u);
  });
  return () => {
    c(), s = 0;
  };
}
const lm = [
  "image",
  "position",
  "size",
  "repeat",
  "composite"
];
function hr(r, o) {
  for (const c of lm)
    r.style.removeProperty(`-webkit-mask-${c}`), r.style.removeProperty(`mask-${c}`);
  if (!o) return;
  const s = {
    ...o,
    repeat: "no-repeat",
    composite: "exclude"
  };
  for (const c of lm)
    r.style.setProperty(`-webkit-mask-${c}`, c === "composite" ? "xor" : s[c]), r.style.setProperty(`mask-${c}`, s[c]);
}
function Us(r, o, s, c) {
  let u = xd.get(o);
  u || (u = {
    content: o,
    lenses: 0,
    members: [],
    name: `glisse-lens-${Gm++}`,
    standIn: !1,
    built: "",
    placed: "",
    version: 0
  }, xd.set(o, u));
  const f = u;
  f.lenses++;
  const m = {
    glass: r,
    options: s,
    replaces: c,
    amount: 1
  };
  let v = !1;
  const h = () => {
    m.fit = sf(r, s) ?? void 0;
  }, y = {
    setActive(w) {
      w !== v && (v = w, v ? (f.members.push(m), h()) : (f.members.splice(f.members.indexOf(m), 1), c && hr(c)), wd(f));
    },
    update(w) {
      w !== void 0 && (m.amount = Jt(w, 0, 1)), v && wd(f);
    },
    refit() {
      v && (h(), wd(f));
    },
    destroy() {
      y.setActive(!1), !(--f.lenses > 0) && (f.graph?.filter.remove(), xd.delete(o));
    }
  };
  return y;
}
function Fx(r, o) {
  const s = `glisse-bend-${Gm++}`;
  let c = null, u = null, f = "", m = 0, v = 0;
  const h = () => {
    if (!c || !u) return;
    const { width: y, height: w, dispersion: p, blur: x } = c, S = c.reach * m;
    rf(u, [{
      x: 0,
      y: 0,
      width: y,
      height: w,
      reach: S,
      dispersion: p,
      blur: x * m
    }], y, w, !1), u.filter.id = `${s}-${++v}`, r.style.setProperty("--lg-filter", `url("#${u.filter.id}")`);
  };
  return {
    update(y) {
      y = Math.round(Jt(y, 0, 1) * 20) / 20, y !== m && (m = y, h());
    },
    refit() {
      c = sf(r, o), c && (c.key !== f && (u?.filter.remove(), u = nf([{
        maps: c.maps,
        shine: 0,
        blur: c.blur
      }], !1, !1), wr().append(u.filter), f = c.key), h());
    },
    destroy() {
      u?.filter.remove(), u = null, r.style.removeProperty("--lg-filter");
    }
  };
}
const Sd = /* @__PURE__ */ new Map();
function Wx(r, o, s = r) {
  const c = sf(r, o, s);
  if (!c) return;
  const { maps: u, key: f, shine: m, reach: v, dispersion: h, width: y, height: w } = c, p = `${f}|${v}|${h}`;
  let x = Sd.get(p);
  if (!x) {
    const S = nf([{
      maps: u,
      shine: m
    }], !1, !1);
    rf(S, [{
      x: 0,
      y: 0,
      width: y,
      height: w,
      reach: v,
      dispersion: h,
      blur: 0
    }], y, w, !1), x = `glisse-backdrop-${Sd.size}`, S.filter.id = x, wr().append(S.filter), Sd.set(p, x);
  }
  r.style.setProperty("--lg-filter", `url("#${x}") var(--lg-finish, saturate(1.5))`);
}
const Ix = /^(IMG|VIDEO|CANVAS)$/, Px = `#version 300 es
out vec2 st;
void main() {
  vec2 corner = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  st = vec2(corner.x + 1.0, 1.0 - corner.y) * 0.5;
  gl_Position = vec4(corner, 0.0, 1.0);
}`, e1 = `#version 300 es
precision highp float;
uniform sampler2D under;
uniform vec2 size;
uniform float radius;
uniform float curve;
uniform float turn;
uniform float depth;
uniform float bend;
uniform float split;
uniform float zoom;
uniform float soft;
uniform float finest;
uniform vec2 origin;
uniform vec2 span;
uniform float saturation;
uniform float gain;
uniform vec3 light;
uniform vec4 tint;
uniform float backed;
uniform int count;
uniform vec4 boxes[4];
uniform float rounds[4];
uniform float curves[4];
uniform vec4 paints[4];
in vec2 st;
out vec4 colour;

// A coarse level read once shows its texels as blocks. Nine readings a texel
// apart, weighted as a Gaussian, one level finer, are as soft and smooth.
vec3 media(vec2 point, float level) {
  vec2 uv = (origin + point) / span;
  if (level < 0.5) return textureLod(under, uv, level).rgb;
  float finer = max(level - 1.0, 0.0);
  vec2 step_ = exp2(finer) / vec2(textureSize(under, 0));
  vec3 sum = textureLod(under, uv, finer).rgb * 4.0;
  sum += (textureLod(under, uv + vec2(step_.x, 0.0), finer).rgb + textureLod(under, uv - vec2(step_.x, 0.0), finer).rgb +
          textureLod(under, uv + vec2(0.0, step_.y), finer).rgb + textureLod(under, uv - vec2(0.0, step_.y), finer).rgb) * 2.0;
  sum += textureLod(under, uv + step_, finer).rgb + textureLod(under, uv - step_, finer).rgb +
         textureLod(under, uv + vec2(step_.x, -step_.y), finer).rgb + textureLod(under, uv + vec2(-step_.x, step_.y), finer).rgb;
  return sum / 16.0;
}

// The way a corner's curve faces where it passes through a point, the curve
// being x^e + y^e = 1: e is 2 for a circle's and more for a squarer one, as
// CSS's corner-shape has it (see lens.ts). The larger of the two is brought
// to 1 first, as a high power of a small number is nothing at all.
vec2 facing(vec2 at, float e) {
  return normalize(pow(at / max(at.x, at.y), vec2(e - 1.0)));
}

// The point of that curve in line with a point, from the corner's centre.
vec2 onto(vec2 at, float e) {
  float most = max(at.x, at.y);
  return at / (most * pow(pow(at.x / most, e) + pow(at.y / most, e), 1.0 / e));
}

// How far outside a rounded box's edge a point is, given how far past the
// centre of its nearest corner it is, the corner being r across. In a corner
// squarer than a circle's there's no formula for it: from the point of the
// curve it's in line with, it's a few steps along the curve to the nearest.
float outside(vec2 corner, float r, float e) {
  if (e == 2.0 || r <= 0.0 || corner.x <= 0.0 || corner.y <= 0.0)
    return length(max(corner, 0.0)) + min(max(corner.x, corner.y), 0.0) - r;
  vec2 at = corner / r;
  vec2 near = onto(at, e);
  for (int i = 0; i < 6; i++) {
    vec2 along = facing(near, e).yx * vec2(-1.0, 1.0);
    near = onto(max(near + along * dot(at - near, along), 1e-6), e);
  }
  return sign(dot(at - near, facing(near, e))) * distance(at, near) * r;
}

// What's under the glass at a point: the media, if there is any, then each
// layer over it, a rounded box of one colour, softened as far as the frost.
vec4 seen(vec2 point, float level) {
  vec4 shown = backed > 0.5 ? vec4(media(point, level), 1.0) : vec4(0.0);
  float feather = max(1.0, exp2(soft) * 0.5);
  for (int i = 0; i < 4; i++) {
    if (i >= count) break;
    float away = outside(abs(point - boxes[i].xy) - boxes[i].zw + rounds[i], rounds[i], curves[i]);
    float cover = clamp(0.5 - away / feather, 0.0, 1.0) * paints[i].a;
    shown = shown * (1.0 - cover) + vec4(paints[i].rgb * cover, cover);
  }
  return shown;
}

void main() {
  vec2 point = st * size;
  vec2 from = point - size * 0.5;
  float edge = outside(abs(from) - size * 0.5 + radius, radius, curve);

  // The way in from the rim, turned smoothly round each corner.
  vec2 round = abs(from) - size * 0.5 + turn;
  vec2 out_ = round.x > 0.0 && round.y > 0.0
    ? sign(from) * (curve == 2.0 ? normalize(round) : facing(round, curve))
    : round.x > round.y ? vec2(sign(from.x), 0.0) : vec2(0.0, sign(from.y));

  float x = clamp(-edge / max(depth, 0.001), 0.0, 1.0);
  float pull = bend * (1.0 - sqrt((2.0 - x) * x));
  vec2 base = size * 0.5 + from / zoom - out_ * pull;
  vec2 spread = out_ * pull * split;
  // What's bent is also squeezed, so it's read a little softer.
  float level = max(0.0, finest + soft);

  vec4 shown;
  if (dot(spread, spread) < 0.04) {
    shown = seen(base, level);
  } else {
    // Read as softly as the readings are apart, so the colours run into each other and don't band.
    float wide = max(level, finest + log2(max(length(spread) / 3.0, 1.0)));
    vec4 a = seen(base + spread, wide);
    vec4 b = seen(base + spread * 0.6667, wide);
    vec4 c = seen(base + spread * 0.3333, wide);
    vec4 d = seen(base, wide);
    vec4 e = seen(base - spread * 0.3333, wide);
    vec4 f = seen(base - spread * 0.6667, wide);
    vec4 g = seen(base - spread, wide);
    shown = vec4(
      (a.r + b.r * 0.6667 + c.r * 0.3333) * 0.5,
      (b.g * 0.3333 + c.g * 0.6667 + d.g + e.g * 0.6667 + f.g * 0.3333) / 3.0,
      (e.b * 0.3333 + f.b * 0.6667 + g.b) * 0.5,
      (a.a + b.a + c.a + d.a + e.a + f.a + g.a) / 7.0
    );
  }

  // Colours are held times their alpha.
  shown.rgb = min(shown.rgb * gain, shown.a);
  float grey = dot(shown.rgb, vec3(0.2126, 0.7152, 0.0722));
  shown.rgb = clamp(mix(vec3(grey), shown.rgb, saturation), 0.0, shown.a);
  shown = shown * (1.0 - tint.a) + vec4(tint.rgb * tint.a, tint.a);

  // The rim catches the light as the system's key and fill highlights do: a
  // fine line along the edge and a soft glow inside it, brightest where they
  // face the light from the upper left and, less, its echo from the lower right.
  if (light.y > 0.0) {
    float line = clamp(1.0 + edge / light.x, 0.0, 1.0);
    float glow = clamp(1.0 + edge / light.z, 0.0, 1.0);
    float key = clamp(dot(out_, vec2(-0.7071, -0.7071)), 0.0, 1.0);
    float fill = clamp(dot(out_, vec2(0.7071, 0.7071)), 0.0, 1.0);
    float lit = light.y * (0.3 + 0.7 * max(key, 0.6 * fill)) * max(line * line, 0.45 * glow * glow);
    shown = shown * (1.0 - lit) + vec4(lit);
  }
  colour = shown * clamp(0.5 - edge, 0.0, 1.0);
}`, t1 = [
  "size",
  "radius",
  "curve",
  "turn",
  "depth",
  "bend",
  "split",
  "zoom",
  "soft",
  "finest",
  "origin",
  "span",
  "saturation",
  "gain",
  "light",
  "tint",
  "backed",
  "count",
  "boxes",
  "rounds",
  "curves",
  "paints"
];
let Ea, Ed = 0, am = 0;
function Ta() {
  if (Ea !== void 0) return Ea;
  if (Ea = null, typeof document > "u") return null;
  try {
    Ea = l1();
  } catch {
  }
  return Ea;
}
function l1() {
  const r = document.createElement("canvas"), o = r.getContext?.("webgl2", {
    antialias: !1,
    depth: !1,
    stencil: !1,
    premultipliedAlpha: !0
  }), s = document.createElement("canvas").getContext?.("2d", { willReadFrequently: !0 });
  if (!o || !s) return null;
  const c = o.createProgram();
  for (const [f, m] of [[o.VERTEX_SHADER, Px], [o.FRAGMENT_SHADER, e1]]) {
    const v = o.createShader(f);
    o.shaderSource(v, m), o.compileShader(v), o.attachShader(c, v);
  }
  if (o.linkProgram(c), !o.getProgramParameter(c, o.LINK_STATUS)) return null;
  o.useProgram(c), o.uniform1i(o.getUniformLocation(c, "under"), 0), o.pixelStorei(o.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !0), o.enable(o.SCISSOR_TEST), r.addEventListener("webglcontextlost", () => {
    document.visibilityState !== "hidden" && (Ed = performance.now() - am > 1e4 ? 1 : Ed + 1), Ea = Ed > 3 ? null : void 0;
    for (const f of fr.values()) f.texture = null;
  }, { once: !0 }), am = performance.now();
  const u = o.createTexture();
  return o.bindTexture(o.TEXTURE_2D, u), o.texParameteri(o.TEXTURE_2D, o.TEXTURE_MIN_FILTER, o.LINEAR), o.texImage2D(o.TEXTURE_2D, 0, o.RGBA, 1, 1, 0, o.RGBA, o.UNSIGNED_BYTE, /* @__PURE__ */ new Uint8Array(4)), o.viewport(0, 0, 1, 1), o.scissor(0, 0, 1, 1), o.drawArrays(o.TRIANGLES, 0, 3), s.drawImage(r, 0, 0), o.deleteTexture(u), {
    canvas: r,
    gl: o,
    at: Object.fromEntries(t1.map((f) => [f, o.getUniformLocation(c, f)])),
    largest: Math.min(Number(o.getParameter(o.MAX_TEXTURE_SIZE)) || 4096, 8192),
    pen: s
  };
}
const a1 = 3e4, fr = /* @__PURE__ */ new Map();
function Vm(r) {
  const [o, s] = r instanceof HTMLImageElement ? [r.naturalWidth, r.naturalHeight] : r instanceof HTMLVideoElement ? [r.videoWidth, r.videoHeight] : [r.width, r.height];
  return !o || !s || r instanceof HTMLImageElement && !r.complete || r instanceof HTMLVideoElement && r.readyState < 2 ? null : [o, s];
}
const n1 = ({ media: r, shot: o }, s) => r instanceof HTMLImageElement ? i1(r) : r instanceof HTMLVideoElement ? o ?? r.currentTime : s, nm = /* @__PURE__ */ new WeakMap();
function i1(r) {
  const o = r.currentSrc || r.src;
  if (typeof r.decode != "function") return o;
  let s = nm.get(r);
  if (s?.of !== o) {
    const c = {
      of: o,
      done: !1
    };
    nm.set(r, s = c);
    const u = () => {
      c.done = !0;
    };
    r.decode().then(u, u);
  }
  return s.done ? o : `${o} `;
}
function r1(r) {
  const o = r.media;
  if (o instanceof HTMLCanvasElement) return;
  const s = () => {
    if (!r.barred) return;
    r.barred = !1;
    const f = [...r.again];
    r.again.clear();
    for (const m of f) m();
  }, c = o instanceof HTMLVideoElement ? "loadeddata" : "load";
  if (o.addEventListener(c, s), r.unwatch = () => o.removeEventListener(c, s), !(o instanceof HTMLVideoElement) || !o.requestVideoFrameCallback) return;
  r.shot = 0;
  const u = () => {
    r.held && (r.shot++, o.requestVideoFrameCallback(u));
  };
  o.requestVideoFrameCallback(u);
}
function im(r, o, s) {
  if (o.barred) return !1;
  if (o.frame === s) return !!o.texture;
  o.frame = s;
  const { media: c } = o;
  if (!c.isConnected) return !!o.texture;
  c instanceof HTMLCanvasElement && (qd = !0);
  const u = Vm(c);
  if (!u) return !!o.texture;
  const f = n1(o, s);
  if (o.texture && f === o.shows) return !0;
  const { gl: m } = r;
  o.texture ? m.bindTexture(m.TEXTURE_2D, o.texture) : (o.texture = m.createTexture(), m.bindTexture(m.TEXTURE_2D, o.texture), m.texParameteri(m.TEXTURE_2D, m.TEXTURE_MIN_FILTER, m.LINEAR_MIPMAP_LINEAR), m.texParameteri(m.TEXTURE_2D, m.TEXTURE_MAG_FILTER, m.LINEAR), m.texParameteri(m.TEXTURE_2D, m.TEXTURE_WRAP_S, m.CLAMP_TO_EDGE), m.texParameteri(m.TEXTURE_2D, m.TEXTURE_WRAP_T, m.CLAMP_TO_EDGE));
  try {
    const v = Math.min(1, r.largest / u[0], r.largest / u[1]);
    if (v < 1) {
      const h = r.pen.canvas;
      h.width = Math.floor(u[0] * v), h.height = Math.floor(u[1] * v), r.pen.drawImage(c, 0, 0, h.width, h.height), m.texImage2D(m.TEXTURE_2D, 0, m.RGBA, m.RGBA, m.UNSIGNED_BYTE, h), [o.width, o.height] = [h.width, h.height];
    } else
      m.texImage2D(m.TEXTURE_2D, 0, m.RGBA, m.RGBA, m.UNSIGNED_BYTE, c), [o.width, o.height] = u;
  } catch {
    o.barred = !0, m.deleteTexture(o.texture), o.texture = null;
    for (const v of o.lenses) v.bar();
    return !1;
  }
  return m.generateMipmap(m.TEXTURE_2D), o.shows = f, o.version++, !0;
}
function rm(r, o) {
  const [, s, c] = new RegExp(`${o}\\(\\s*([\\d.]+)(%?)\\s*\\)`).exec(r) ?? [];
  return s ? parseFloat(s) / (c ? 100 : 1) : 1;
}
function $m(r) {
  const o = r.getPropertyValue("--lg-filter");
  if (o.trim()) return {
    gain: rm(o, "brightness"),
    saturation: rm(o, "saturate")
  };
  const s = parseFloat(r.getPropertyValue("--lg-gain")), c = parseFloat(r.getPropertyValue("--lg-saturate"));
  return {
    gain: Number.isFinite(s) ? s : 1,
    saturation: Number.isFinite(c) ? c : 1.5
  };
}
function o1(r, o, s) {
  const c = r.getBoundingClientRect(), u = s.objectFit;
  if (u === "fill" || !u) return c;
  const f = c.width / o[0], m = c.height / o[1];
  let v = u === "cover" ? Math.max(f, m) : u === "contain" ? Math.min(f, m) : 1;
  if (u === "none" || u === "scale-down") {
    const S = r.offsetWidth ? c.width / r.offsetWidth : 1;
    v = u === "none" ? S : Math.min(S, f, m);
  }
  const h = o[0] * v, y = o[1] * v, [w = "50%", p = "50%"] = s.objectPosition.split(" "), x = (S, E, R) => S.endsWith("%") ? E * parseFloat(S) / 100 : (parseFloat(S) || 0) * R;
  return new DOMRect(c.x + x(w, c.width - h, r.offsetWidth ? c.width / r.offsetWidth : 1), c.y + x(p, c.height - y, r.offsetHeight ? c.height / r.offsetHeight : 1), h, y);
}
const Ma = /* @__PURE__ */ new Set();
let an = 0, Ms = 0, qd = !1;
const om = -1;
let as;
function s1() {
  as || (as = new MessageChannel(), as.port1.onmessage = () => {
    an === om && (an = Ma.size ? requestAnimationFrame(uf) : 0);
  }), an = om, as.port2.postMessage(0);
}
function uf() {
  Ms++, qd = !1;
  const r = Ta();
  if (r) for (const o of Ma) o.draw(r, Ms);
  else {
    for (const o of [...Ma]) o.bar(!0);
    Ma.clear();
  }
  Ma.size ? qd && typeof MessageChannel < "u" ? s1() : an = requestAnimationFrame(uf) : an = 0;
}
const ns = /* @__PURE__ */ new Map();
let Td;
function sm(r) {
  let o = ns.get(r);
  if (o) return o;
  if (Td === void 0) {
    const v = document.createElement("canvas");
    v.width = v.height = 1, Td = v.getContext("2d", { willReadFrequently: !0 });
  }
  const s = Td;
  if (!s) return [
    0,
    0,
    0,
    0
  ];
  s.clearRect(0, 0, 1, 1), s.fillStyle = "#0000", s.fillStyle = r, s.fillRect(0, 0, 1, 1);
  const [c = 0, u = 0, f = 0, m = 0] = s.getImageData(0, 0, 1, 1).data;
  return o = [
    c / 255,
    u / 255,
    f / 255,
    m / 255
  ], ns.size > 64 && ns.clear(), ns.set(r, o), o;
}
const c1 = (r) => Ix.test(r.tagName) && !!Ta(), u1 = () => !!Ta();
function d1(r, o, s) {
  const c = parseFloat(r.getPropertyValue("--lg-glass-depth"));
  return Number.isFinite(c) ? Math.max(0, Math.min(1, c)) * Math.min(o.width, o.height) / 2 : Os(o, s);
}
const f1 = (r) => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 ${r.width} ${r.height}' preserveAspectRatio='none'>${r.exponent ? `<path d='${jx(r)}'/>` : `<rect width='${r.width}' height='${r.height}' rx='${r.radius}'/>`}</svg>`)}")`;
function Qm(r, o, s, c = {}) {
  const { layers: u, replaces: f, tune: m, instead: v } = c;
  let h = null;
  const y = document.createElement("i");
  y.className = "lg-drawn", y.setAttribute("aria-hidden", "true");
  const w = document.createElement("canvas"), p = w.getContext("2d");
  y.append(w);
  let x = o ? fr.get(o) : void 0;
  o && !x && (x = {
    media: o,
    texture: null,
    width: 0,
    height: 0,
    shows: void 0,
    frame: -1,
    version: 0,
    barred: !1,
    lenses: /* @__PURE__ */ new Set(),
    held: 0,
    again: /* @__PURE__ */ new Set()
  }, fr.set(o, x)), x && !x.held++ && (clearTimeout(x.spare), x.unwatch?.(), r1(x));
  const S = x ?? null, E = xr(() => {
    if (O || matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)").matches) return;
    const T = Ta();
    T && S && !S.texture && o instanceof HTMLImageElement && im(T, S, Ms);
  }), R = /* @__PURE__ */ new Float32Array(16), z = /* @__PURE__ */ new Float32Array(4), L = /* @__PURE__ */ new Float32Array(4), V = /* @__PURE__ */ new Float32Array(16);
  let $ = !1, O = !1, U = null, C = 0, _ = 0, j = 0, J = 0, Y = 1.5, le = 1, P = 1, de = "", me = "", se = "", ne = "", X = null, ie = null;
  const Z = () => {
    if (X = getComputedStyle(r), ie = o ? getComputedStyle(o) : null, U = nn(r, X), !U) return;
    if (m) {
      C = m.depth * Math.min(U.width, U.height) / 2;
      const F = !Nl(r);
      _ = F ? m.bend * C : 0, { dispersion: j, blur: J } = m, Y = m.saturate ?? 1.5, le = 1, P = F ? m.zoom ?? 1 : 1;
    } else {
      C = d1(X, U, s);
      const F = of(X, U, s);
      _ = F.reach / Math.max(Os(U, s), 1e-3) * C * 0.5, j = F.dispersion;
      const ae = parseFloat(X.getPropertyValue("--lg-blur"));
      J = Number.isFinite(ae) ? ae : 3, { gain: le, saturation: Y } = $m(X);
      const re = parseFloat(X.getPropertyValue("--lg-glass-zoom"));
      P = Number.isFinite(re) ? Math.max(0.25, Math.min(8, re)) : 1;
    }
    se = f ? f1(U) : "";
    const T = [
      U.width,
      U.height,
      U.radius,
      U.exponent ?? 2,
      C,
      _,
      j,
      J,
      Y,
      le,
      P
    ].join("|");
    T !== me && (me = T, de = "", ne = "");
  }, ge = (T) => {
    T ? y.parentNode !== r && r.prepend(y) : (y.remove(), r.removeAttribute("data-drawn"));
  }, Se = () => {
    O || !h || (h.setActive(!1), h.destroy(), h = null, $ && ($ = !1, He.setActive(!0)));
  }, be = {
    bar(T) {
      u && !T || (ge(!1), f && hr(f), ne = "", S?.lenses.delete(be), Ma.delete(be), !(h || !v) && (h = v(), T || S?.again.add(Se), $ && h.setActive(!0)));
    },
    draw(T, F) {
      if (!p || !U || !X || (r.offsetWidth !== U.width || r.offsetHeight !== U.height) && (Z(), !U))
        return;
      const ae = r.getBoundingClientRect();
      if (!ae.width || !ae.height || ae.bottom < 0 || ae.right < 0 || ae.top > innerHeight || ae.left > innerWidth || y.checkVisibility?.() === !1) return;
      const re = Math.min(devicePixelRatio || 1, 2);
      let he = ae;
      const K = S && !(S.barred && u) ? S : null;
      if (K && o && ie) {
        if (!im(T, K, F)) return;
        const _e = Vm(o);
        if (!_e || (he = o1(o, _e, ie), !he.width || !he.height)) return;
      }
      if (y.parentNode !== r && ge(!0), f && !K) {
        const _e = f.getBoundingClientRect(), Ce = f.offsetWidth ? _e.width / f.offsetWidth : 1, at = `${((ae.x - _e.x) / Ce).toFixed(2)}px ${((ae.y - _e.y) / Ce).toFixed(2)}px, 0 0`, rt = `${(ae.width / Ce).toFixed(2)}px ${(ae.height / Ce).toFixed(2)}px, 100% 100%`;
        at + rt !== ne && (ne = at + rt, hr(f, {
          image: `${se}, linear-gradient(#000, #000)`,
          position: at,
          size: rt
        }));
      }
      let oe = 0;
      for (const _e of u?.() ?? []) {
        if (oe === 4) break;
        const Ce = _e.getBoundingClientRect();
        if (!Ce.width || !Ce.height) continue;
        const at = getComputedStyle(_e), [rt, Ht, Rl, Kl] = sm(at.backgroundColor), pl = Kl * (parseFloat(at.opacity) || 0);
        if (pl <= 0) continue;
        const Lt = _e.offsetWidth ? Ce.width / _e.offsetWidth : 1;
        R.set([
          (Ce.x + Ce.width / 2 - ae.x) * re,
          (Ce.y + Ce.height / 2 - ae.y) * re,
          Ce.width / 2 * re,
          Ce.height / 2 * re
        ], oe * 4);
        const Cl = nn(_e, at);
        z[oe] = (Cl?.radius ?? 0) * Lt * re, L[oe] = Cl?.exponent ?? 2, V.set([
          rt,
          Ht,
          Rl,
          pl
        ], oe * 4), oe++;
      }
      const W = X.backgroundColor, ce = [
        (ae.x - he.x).toFixed(2),
        (ae.y - he.y).toFixed(2),
        ae.width.toFixed(2),
        ae.height.toFixed(2),
        he.width.toFixed(2),
        he.height.toFixed(2),
        re,
        C,
        _,
        j,
        J,
        W,
        K?.version,
        oe,
        oe ? R.subarray(0, oe * 4).join() + z.subarray(0, oe).join() + L.subarray(0, oe).join() + V.subarray(0, oe * 4).join() : ""
      ].join("|");
      if (ce === de) return;
      de = ce;
      const xe = Math.round(ae.width * re), A = Math.round(ae.height * re), { gl: I, at: ue } = T, ze = (_e) => Math.ceil(_e * 1.25 / 64) * 64;
      T.canvas.width < xe && (T.canvas.width = ze(xe)), T.canvas.height < A && (T.canvas.height = ze(A));
      const Te = Math.min(ae.width, ae.height) / Math.min(U.width, U.height) * re, lt = Math.min(Math.max(U.radius, C), Math.min(U.width, U.height) / 2);
      I.viewport(0, 0, xe, A), I.scissor(0, 0, xe, A), I.clearColor(0, 0, 0, 0), I.clear(I.COLOR_BUFFER_BIT), I.activeTexture(I.TEXTURE0), I.bindTexture(I.TEXTURE_2D, K?.texture ?? null), I.uniform1f(ue.backed, K ? 1 : 0), I.uniform1i(ue.count, oe), oe && (I.uniform4fv(ue.boxes, R), I.uniform1fv(ue.rounds, z), I.uniform1fv(ue.curves, L), I.uniform4fv(ue.paints, V)), I.uniform2f(ue.size, xe, A), I.uniform1f(ue.radius, U.radius * Te), I.uniform1f(ue.curve, U.exponent ?? 2), I.uniform1f(ue.turn, lt * Te), I.uniform1f(ue.depth, C * Te), I.uniform1f(ue.bend, _ * Te), I.uniform1f(ue.split, 0.2 * j), I.uniform1f(ue.zoom, P), I.uniform2f(ue.origin, (ae.x - he.x) * re, (ae.y - he.y) * re), I.uniform2f(ue.span, he.width * re, he.height * re);
      const mt = S ? Math.max(S.width / (he.width * re), S.height / (he.height * re)) : 1;
      I.uniform1f(ue.finest, Math.log2(Math.max(mt, 1e-3))), I.uniform1f(ue.soft, Math.log2(Math.max(1, 2.5 * J * Te))), I.uniform1f(ue.saturation, Y), I.uniform1f(ue.gain, le), I.uniform3f(ue.light, 1.5 * re, m?.rim ?? 0, Math.max(1.5 * re, 0.07 * Math.min(xe, A))), I.uniform4f(ue.tint, ...sm(W)), I.drawArrays(I.TRIANGLES, 0, 3), w.width !== xe || w.height !== A ? (w.width = xe, w.height = A) : p.clearRect(0, 0, xe, A), p.drawImage(T.canvas, 0, T.canvas.height - A, xe, A, 0, 0, xe, A), r.hasAttribute("data-drawn") || r.setAttribute("data-drawn", "whole");
    }
  }, He = {
    setActive(T) {
      if (T !== $) {
        if ($ = T, v && !h && (u ? !Ta() : S?.barred) && (h = v(), Ta() && S?.again.add(Se)), h) return h.setActive(T);
        if ($) {
          if (S?.barred && !u || !Ta()) return;
          Z(), ge(!0), S?.lenses.add(be), Ma.add(be), be.draw(Ta(), Ms), an || (an = requestAnimationFrame(uf));
        } else
          ge(!1), f && hr(f), ne = "", S?.lenses.delete(be), Ma.delete(be);
      }
    },
    update(T) {
      h?.update(T);
    },
    refit() {
      h ? h.refit() : $ && Z();
    },
    destroy() {
      O || (O = !0, E(), He.setActive(!1), h?.destroy(), S?.again.delete(Se), !(!S || !o || --S.held > 0) && (S.spare = setTimeout(() => {
        S.held || (S.unwatch?.(), S.texture && Ea && Ea.gl.deleteTexture(S.texture), S.texture = null, fr.get(o) === S && fr.delete(o));
      }, a1)));
    }
  };
  return He;
}
const cm = () => Ds() && !!Zm(), g1 = (r, o, s) => Math.min(s, Math.max(o, r)), h1 = `#version 300 es
out vec2 uv;
out vec2 st;
void main() {
  vec2 corner = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  uv = vec2(corner.x + 1.0, 1.0 - corner.y) * 0.5;
  st = (corner + 1.0) * 0.5;
  gl_Position = vec4(corner, 0.0, 1.0);
}`, p1 = `#version 300 es
precision highp float;
uniform sampler2D under;
uniform sampler2D field;
uniform vec2 size;
uniform vec2 window;
uniform vec2 origin;
uniform float scale;
uniform float reach;
uniform float split;
in vec2 st;
out vec4 colour;

vec4 at(vec2 point) {
  vec2 from = (origin + point * scale) / window;
  if (any(lessThan(from, vec2(0.0))) || any(greaterThan(from, vec2(1.0)))) return vec4(0.0);
  return texture(under, from);
}

void main() {
  vec2 point = st * size;
  vec2 pull = texture(field, st).rg * reach;
  vec4 red = at(point - pull * (1.0 + 0.2 * split));
  vec4 green = at(point - pull * (1.0 + 0.1 * split));
  vec4 blue = at(point - pull);
  colour = vec4(red.r, green.g, blue.b, (red.a + green.a + blue.a) / 3.0);
}`, m1 = `#version 300 es
precision highp float;
uniform sampler2D under;
uniform vec2 stride;
in vec2 st;
out vec4 colour;
void main() {
  vec4 sum = vec4(0.0);
  float total = 0.0;
  for (int i = -8; i <= 8; i++) {
    float x = float(i) * 0.375;
    float weight = exp(-0.5 * x * x);
    sum += texture(under, st + stride * x) * weight;
    total += weight;
  }
  colour = sum / total;
}`, v1 = `#version 300 es
precision highp float;
uniform sampler2D under;
uniform sampler2D field;
uniform float saturation;
uniform float gain;
uniform vec4 tint;
in vec2 uv;
out vec4 colour;
void main() {
  vec4 lens = texture(field, uv);
  vec4 seen = texture(under, uv);
  seen.rgb = min(seen.rgb * gain, seen.a);
  float grey = dot(seen.rgb, vec3(0.2126, 0.7152, 0.0722));
  seen.rgb = clamp(mix(vec3(grey), seen.rgb, saturation), 0.0, seen.a);
  seen.rgb = seen.rgb * (1.0 - tint.a) + tint.rgb * tint.a * seen.a;
  colour = seen * min(lens.b, lens.a);
}`;
let _a;
function Zm() {
  if (_a !== void 0) return _a;
  if (_a = null, typeof document > "u") return null;
  try {
    _a = b1();
  } catch {
  }
  return _a;
}
function b1() {
  const r = document.createElement("canvas"), o = document.createElement("canvas"), s = r.getContext?.("webgl2", {
    antialias: !1,
    depth: !1,
    stencil: !1
  }), c = o.getContext?.("2d");
  if (!s || !c) return null;
  const u = (w, ...p) => {
    const x = s.createProgram();
    for (const [S, E] of [[s.VERTEX_SHADER, h1], [s.FRAGMENT_SHADER, w]]) {
      const R = s.createShader(S);
      s.shaderSource(R, E), s.compileShader(R), s.attachShader(x, R);
    }
    return s.linkProgram(x), s.getProgramParameter(x, s.LINK_STATUS) ? (s.useProgram(x), s.uniform1i(s.getUniformLocation(x, "under"), 0), s.uniform1i(s.getUniformLocation(x, "field"), 1), {
      program: x,
      at: Object.fromEntries(p.map((S) => [S, s.getUniformLocation(x, S)]))
    }) : null;
  }, f = u(p1, "size", "window", "origin", "scale", "reach", "split"), m = u(m1, "stride"), v = u(v1, "saturation", "gain", "tint");
  if (!f || !m || !v) return null;
  s.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !0), s.enable(s.SCISSOR_TEST);
  const h = ei(s), y = s.createFramebuffer();
  return r.addEventListener("webglcontextlost", () => {
    _a = void 0;
  }), {
    canvas: r,
    gl: s,
    bend: f,
    soften: m,
    finish: v,
    under: h,
    largest: Number(s.getParameter(s.MAX_TEXTURE_SIZE)) || 4096,
    drawn: /* @__PURE__ */ new Map(),
    frame: y,
    paper: o,
    pen: c
  };
}
function ei(r) {
  const o = r.createTexture();
  return r.bindTexture(r.TEXTURE_2D, o), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_MIN_FILTER, r.LINEAR), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_MAG_FILTER, r.LINEAR), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_WRAP_S, r.CLAMP_TO_EDGE), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_WRAP_T, r.CLAMP_TO_EDGE), o;
}
const um = (r, o) => r?.endsWith("%") ? parseFloat(r) / 100 : r === "left" || r === "top" ? 0 : r === "right" || r === "bottom" ? 1 : o;
function Gd(r, o, s) {
  r.beginPath(), s > 0 && r.roundRect ? r.roundRect(o.x, o.y, o.width, o.height, Math.min(s, o.width / 2, o.height / 2)) : r.rect(o.x, o.y, o.width, o.height);
}
function is(r, o, s, c, u, f, m, v) {
  if (!s || !c || !u.width || !u.height) return;
  let h = u.width, y = u.height;
  const w = Math.max(u.width / s, u.height / c), p = Math.min(u.width / s, u.height / c), x = f === "cover" ? w : f === "contain" ? p : f === "scale-down" ? Math.min(1, p) : f === "none" ? 1 : 0;
  x && (h = s * x, y = c * x);
  const [S, E] = m.split(" ");
  r.save(), Gd(r, u, v), r.clip(), r.drawImage(o, u.x + (u.width - h) * um(S, 0.5), u.y + (u.height - y) * um(E, 0.5), h, y), r.restore();
}
function Km(r) {
  const o = [];
  let s = 0, c = 0;
  for (let u = 0; u < r.length; u++) r[u] === "(" ? s++ : r[u] === ")" ? s-- : r[u] === "," && !s && (o.push(r.slice(c, u).trim()), c = u + 1);
  return o.push(r.slice(c).trim()), o;
}
const y1 = {
  top: 0,
  right: 90,
  bottom: 180,
  left: 270
};
function x1(r, o, s) {
  const c = /^linear-gradient\((.*)\)$/s.exec(o)?.[1];
  if (!c) return null;
  const u = Km(c);
  let f = 180;
  const m = u[0];
  if (/^-?[\d.]+deg$/.test(m))
    f = parseFloat(m), u.shift();
  else if (m.startsWith("to ")) {
    const [R, z] = m.slice(3).split(" ");
    if (z === void 0) f = y1[R] ?? 180;
    else {
      const L = R === "left" || z === "left" ? -1 : 1, V = R === "top" || z === "top" ? 1 : -1;
      f = Math.atan2(L * s.height, V * s.width) * 180 / Math.PI;
    }
    u.shift();
  }
  const v = f * Math.PI / 180, h = Math.sin(v), y = -Math.cos(v), w = (Math.abs(s.width * h) + Math.abs(s.height * y)) / 2, p = s.x + s.width / 2, x = s.y + s.height / 2, S = r.createLinearGradient(p - h * w, x - y * w, p + h * w, x + y * w), E = u.map((R) => {
    const z = /^(.*?)\s+(-?[\d.]+)(%|px)$/.exec(R);
    return z ? {
      colour: z[1],
      at: z[3] === "%" ? parseFloat(z[2]) / 100 : parseFloat(z[2]) / (2 * w)
    } : {
      colour: R,
      at: NaN
    };
  });
  if (E.length < 2) return null;
  Number.isNaN(E[0].at) && (E[0].at = 0), Number.isNaN(E.at(-1).at) && (E.at(-1).at = 1);
  for (let R = 1; R < E.length; R++) {
    if (!Number.isNaN(E[R].at)) continue;
    let z = R;
    for (; Number.isNaN(E[z].at); ) z++;
    for (let L = R; L < z; L++) E[L].at = E[R - 1].at + (E[z].at - E[R - 1].at) * (L - R + 1) / (z - R + 1);
  }
  try {
    let R = 0;
    for (const z of E) S.addColorStop(R = g1(Math.max(z.at, R), 0, 1), z.colour);
  } catch {
    return null;
  }
  return S;
}
const dm = /* @__PURE__ */ new Map();
function fm(r, o) {
  let s = dm.get(r);
  return s || (s = new Image(), s.crossOrigin = "anonymous", s.src = r, dm.set(r, s)), s.complete || s.addEventListener("load", o, { once: !0 }), s;
}
const w1 = [
  "fill",
  "stroke",
  "stroke-width",
  "stroke-linecap",
  "stroke-linejoin",
  "stroke-dasharray",
  "opacity",
  "fill-opacity",
  "stroke-opacity"
];
function S1(r, o) {
  const s = r.cloneNode(!0), c = [r, ...r.querySelectorAll("*")], u = [s, ...s.querySelectorAll("*")];
  c.forEach((m, v) => {
    const h = m === r ? o : getComputedStyle(m);
    for (const y of w1) u[v].style.setProperty(y, h.getPropertyValue(y));
  });
  const f = r.getBoundingClientRect();
  s.setAttribute("xmlns", "http://www.w3.org/2000/svg"), s.setAttribute("width", String(f.width || 1)), s.setAttribute("height", String(f.height || 1));
  for (const m of [
    "width",
    "height",
    "transform",
    "translate",
    "rotate",
    "scale"
  ]) s.style.removeProperty(m);
  return s.style.color = o.color, `data:image/svg+xml,${encodeURIComponent(new XMLSerializer().serializeToString(s))}`;
}
const Jm = (r) => r === "transparent" || /,\s*0\)$|\/\s*0\)$/.test(r);
function E1(r, o, s, c, u) {
  const f = parseFloat(o.borderTopLeftRadius) || 0, m = o.backgroundColor, v = Km(o.backgroundImage).at(-1), h = /^url\(["']?(.*?)["']?\)$/.exec(v)?.[1], y = h ? fm(h, c) : null, w = !Jm(m);
  if (w || v !== "none") {
    const S = o.backgroundSize.split(",").at(-1).trim(), E = o.backgroundPosition.split(",").at(-1).trim();
    u.push({
      element: r,
      alpha: s,
      media: y ?? void 0,
      paint(R, z) {
        if (w && (R.fillStyle = m, Gd(R, z, f), R.fill()), y) {
          if (!this.barred && y.complete && y.naturalWidth) {
            const V = S === "cover" || S === "contain" ? S : S === "auto" ? "none" : "fill";
            is(R, y, y.naturalWidth, y.naturalHeight, z, V, E, f);
          }
          return;
        }
        const L = x1(R, v, z);
        L && (R.fillStyle = L, Gd(R, z, f), R.fill());
      }
    });
  }
  const p = o.objectFit, x = o.objectPosition;
  if (r instanceof HTMLImageElement)
    r.complete || r.addEventListener("load", c, { once: !0 }), u.push({
      element: r,
      alpha: s,
      media: r,
      paint(S, E) {
        !this.barred && r.complete && r.naturalWidth && is(S, r, r.naturalWidth, r.naturalHeight, E, p, x, f);
      }
    });
  else if (r instanceof HTMLVideoElement) u.push({
    element: r,
    alpha: s,
    media: r,
    live: () => `${r.currentTime}|${r.readyState}`,
    paint(S, E) {
      !this.barred && r.readyState >= 2 && is(S, r, r.videoWidth, r.videoHeight, E, p, x, f);
    }
  });
  else if (r instanceof SVGSVGElement) {
    const S = fm(S1(r, o), c);
    u.push({
      element: r,
      alpha: s,
      paint(E, R) {
        S.complete && S.naturalWidth && E.drawImage(S, R.x, R.y, R.width, R.height);
      }
    });
  } else if (r instanceof HTMLCanvasElement) {
    let S = 0;
    u.push({
      element: r,
      alpha: s,
      media: r,
      live: () => S++,
      paint(E, R) {
        !this.barred && r.width && r.height && is(E, r, r.width, r.height, R, "fill", x, f);
      }
    });
  }
}
function T1(r, o, s, c) {
  const u = [], f = document.createRange(), m = s.measureText("x"), v = m.fontBoundingBoxAscent ?? m.actualBoundingBoxAscent, h = m.fontBoundingBoxDescent ?? m.actualBoundingBoxDescent, y = o.textTransform === "uppercase", w = o.textTransform === "lowercase";
  let p = null, x = 0, S = 0, E = 0;
  for (const R of r.data) {
    f.setStart(r, E), f.setEnd(r, E += R.length);
    const z = f.getClientRects()[0];
    if (!z || !z.width || !R.trim()) {
      p = null;
      continue;
    }
    if (p && (Math.abs(z.top - S) > z.height / 2 || z.left < x - 1) && (p = null), !p) {
      const L = z.top + (z.height - v - h) / 2 + v;
      u.push(p = {
        text: "",
        x: z.left - c.left,
        y: L - c.top
      }), S = z.top;
    }
    p.text += y ? R.toUpperCase() : w ? R.toLowerCase() : R, x = z.right;
  }
  return u;
}
function _1(r, o, s, c, u, f) {
  if (!r.data.trim()) return;
  const m = o.getBoundingClientRect(), v = o instanceof HTMLElement && o.offsetHeight ? m.height / o.offsetHeight : 1, h = `${s.fontStyle} ${s.fontWeight} ${parseFloat(s.fontSize) * v}px ${s.fontFamily}`, y = s.letterSpacing === "normal" ? "0px" : `${parseFloat(s.letterSpacing) * v}px`, w = s.webkitTextFillColor || s.color;
  u.font = h;
  const p = T1(r, s, u, m);
  !p.length || Jm(w) || f.push({
    element: o,
    alpha: c,
    paint(x, S) {
      x.font = h, x.fillStyle = w, x.textBaseline = "alphabetic", "letterSpacing" in x && (x.letterSpacing = y);
      for (const E of p) x.fillText(E.text, S.x + E.x, S.y + E.y);
      "letterSpacing" in x && (x.letterSpacing = "0px");
    }
  });
}
const Yd = /* @__PURE__ */ new Map();
function M1(r) {
  const o = Yd.get(r);
  if (o) return o;
  const s = {
    source: r,
    lenses: /* @__PURE__ */ new Set(),
    pieces: [],
    stale: !0,
    version: 0,
    measured: -1,
    from: new DOMRect(),
    boxes: [],
    key: "",
    whole: null,
    stop() {
    }
  }, c = () => {
    s.stale = !0;
  }, u = new MutationObserver((h) => {
    h.some((y) => !(y.target instanceof Element) || !y.target.closest(".lg-drawn")) && c();
  });
  u.observe(r, {
    subtree: !0,
    childList: !0,
    characterData: !0,
    attributes: !0
  });
  const f = new ResizeObserver(c);
  f.observe(r), window.addEventListener("resize", c), r.addEventListener("load", c, !0), document.fonts?.addEventListener?.("loadingdone", c);
  const m = new MutationObserver(c);
  m.observe(document.documentElement, { attributes: !0 });
  const v = matchMedia("(prefers-color-scheme: dark)");
  return v.addEventListener?.("change", c), s.stop = () => {
    m.disconnect(), v.removeEventListener?.("change", c), u.disconnect(), f.disconnect(), window.removeEventListener("resize", c), r.removeEventListener("load", c, !0), document.fonts?.removeEventListener?.("loadingdone", c);
    const { whole: h } = s;
    h && h.of === _a && h.of.gl.deleteTexture(h.texture), s.whole = null;
  }, Yd.set(r, s), s;
}
function z1(r, o) {
  r.stale = !1, r.version++;
  const s = r.pieces = [], c = () => {
    r.version++;
  }, u = (f, m) => {
    const v = getComputedStyle(f);
    if (v.display === "none" || f.classList.contains("lg-drawn") || (m *= parseFloat(v.opacity) || 0, m <= 0)) return;
    const h = v.visibility !== "hidden";
    if (h && E1(f, v, m, c, s), !(f instanceof SVGSVGElement))
      for (const y of f.childNodes) y instanceof Element ? u(y, m) : h && y instanceof Text && _1(y, f, v, m, o, s);
  };
  u(r.source, 1);
}
function N1(r, o, s) {
  if (r.measured === o) return;
  r.measured = o, r.stale && z1(r, s);
  const c = r.from = r.source.getBoundingClientRect();
  let u = `${r.version}`;
  r.boxes = r.pieces.map((f) => {
    const m = f.element.getBoundingClientRect();
    return u += `|${(m.x - c.x).toFixed(2)},${(m.y - c.y).toFixed(2)},${m.width.toFixed(2)},${m.height.toFixed(2)}`, f.live && (u += `,${f.live()}`), m;
  }), r.key = u;
}
function A1(r) {
  const o = document.createElement("canvas");
  o.width = o.height = 1;
  const s = o.getContext("2d");
  try {
    return s.drawImage(r, 0, 0, 1, 1), s.getImageData(0, 0, 1, 1), !0;
  } catch {
    return !1;
  }
}
function Fm(r, o, s, c, u, f, m, v, h) {
  const { gl: y, pen: w, paper: p } = r, x = o.from;
  (p.width !== m || p.height !== v) && (p.width = m, p.height = v);
  const S = () => {
    w.setTransform(1, 0, 0, 1, 0, 0), w.clearRect(0, 0, m, v), w.setTransform(f, 0, 0, f, -c * f, -u * f), w.save(), w.beginPath(), w.rect(x.x, x.y, x.width, x.height), w.clip(), o.pieces.forEach((R, z) => {
      const L = o.boxes[z];
      h && (L.right < h.left || L.left > h.right || L.bottom < h.top || L.top > h.bottom) || (w.globalAlpha = R.alpha, R.paint(w, L));
    }), w.restore();
  }, E = () => {
    y.activeTexture(y.TEXTURE0), y.bindTexture(y.TEXTURE_2D, s), y.texImage2D(y.TEXTURE_2D, 0, y.RGBA, y.RGBA, y.UNSIGNED_BYTE, p);
  };
  S();
  try {
    return E(), !0;
  } catch {
    for (const R of o.pieces) R.media && !R.barred && (R.barred = !A1(R.media));
    p.width = m, S();
    try {
      return E(), !0;
    } catch {
      return !1;
    }
  }
}
const R1 = 1 << 23;
function C1(r, o, s) {
  const { width: c, height: u } = o.from;
  if (!c || !u || o.pieces.some((h) => h.live)) return null;
  const f = Math.min(s, r.largest / Math.max(c, u), Math.sqrt(R1 / (c * u)));
  if (f < Math.min(s, 2)) return null;
  const m = `${o.key}|${f}`;
  let v = o.whole;
  return v?.of === r && v.key === m ? v : (v?.of !== r && (v = o.whole = {
    texture: ei(r.gl),
    of: r,
    key: "",
    density: 0,
    across: 0,
    down: 0
  }), v.key = "", v.density = f, v.across = Math.ceil(c * f), v.down = Math.ceil(u * f), Fm(r, o, v.texture, o.from.x, o.from.y, f, v.across, v.down, null) ? (r.paper.width = r.paper.height = 0, v.key = m, v) : null);
}
const zs = /* @__PURE__ */ new Set();
let Xd = 0, Vd = 0;
function Wm() {
  Vd++;
  for (const r of zs) r.draw(Vd);
  Xd = zs.size ? requestAnimationFrame(Wm) : 0;
}
const rs = /* @__PURE__ */ new Map();
function j1(r, o) {
  r.fillStyle = "#0000", r.fillStyle = o;
  const s = String(r.fillStyle);
  if (s.startsWith("#")) {
    const [v, h, y] = [
      1,
      3,
      5
    ].map((w) => parseInt(s.slice(w, w + 2), 16) / 255);
    return [
      v,
      h,
      y,
      1
    ];
  }
  const [c = 0, u = 0, f = 0, m = 1] = (s.match(/[\d.]+/g) ?? []).map(Number);
  return [
    c / 255,
    u / 255,
    f / 255,
    m
  ];
}
function O1(r, o, s) {
  const c = M1(o), u = document.createElement("i");
  u.className = "lg-drawn", u.setAttribute("aria-hidden", "true");
  const f = document.createElement("canvas"), m = f.getContext("2d");
  u.append(f);
  let v = !1, h = null, y = 0, w = 0, p = 0, x = "", S = null, E = null, R = "", z = "";
  const L = () => {
    const U = getComputedStyle(r);
    if (h = nn(r, U), !h) return;
    ({ reach: y, dispersion: w } = of(U, h, s));
    const C = parseFloat(U.getPropertyValue("--lg-blur"));
    p = Number.isFinite(C) ? C : 3;
    const _ = Math.min(devicePixelRatio || 1, 2), j = [
      h.width,
      h.height,
      h.radius,
      h.exponent ?? 2,
      _,
      JSON.stringify(s)
    ].join("|");
    j !== x && (S = null), x = j;
    const J = [
      j,
      y,
      w,
      p
    ].join("|");
    J !== z && (z = J, R = "");
  }, V = (U) => {
    if (S && E === U) return S;
    let C = rs.get(x);
    if (!C) {
      rs.size > 32 && rs.clear();
      const j = Math.min(devicePixelRatio || 1, 2);
      rs.set(x, C = Ux(h, s, j));
    }
    const { gl: _ } = U;
    return _.activeTexture(_.TEXTURE1), S = ei(_), E = U, _.texImage2D(_.TEXTURE_2D, 0, _.RGBA16F, C.columns, C.rows, 0, _.RGBA, _.FLOAT, C.data), S;
  }, $ = { draw(U) {
    const C = Zm();
    if (!C || !m || !h) return;
    u.parentNode !== r && r.prepend(u);
    const _ = r.getBoundingClientRect();
    if (!_.width || !_.height || _.bottom < 0 || _.right < 0 || _.top > innerHeight || _.left > innerWidth) return;
    N1(c, U, C.pen);
    const j = Math.min(devicePixelRatio || 1, 3), J = Math.min(_.width, _.height) / Math.min(h.width, h.height), Y = y * J / 2, le = p * J, P = Math.ceil(Y * (1 + 0.2 * w)) + 1, de = getComputedStyle(r), me = de.backgroundColor, { gain: se, saturation: ne } = $m(de), X = c.from, ie = [
      (_.x - X.x).toFixed(2),
      (_.y - X.y).toFixed(2),
      _.width.toFixed(2),
      _.height.toFixed(2),
      j,
      Y,
      w,
      le,
      me,
      se,
      ne,
      x,
      c.key
    ].join("|");
    if (ie === R) return;
    R = ie;
    const { gl: Z, pen: ge } = C;
    let Se, be, He, T = 1;
    const F = C1(C, c, j);
    if (F)
      Se = F.texture, be = [F.across, F.down], He = [(_.x - X.x) * F.density, (_.y - X.y) * F.density], T = F.density / j;
    else {
      const A = Math.ceil((_.width + 2 * P) * j), I = Math.ceil((_.height + 2 * P) * j), ue = new DOMRect(_.x - P, _.y - P, _.width + 2 * P, _.height + 2 * P);
      if (!Fm(C, c, C.under, ue.x, ue.y, j, A, I, ue)) return;
      Se = C.under, be = [A, I], He = [P * j, P * j];
    }
    const ae = Math.round(_.width * j), re = Math.round(_.height * j);
    (C.canvas.width < ae || C.canvas.height < re) && (C.canvas.width = Math.max(C.canvas.width, ae), C.canvas.height = Math.max(C.canvas.height, re));
    const he = `${ae}|${re}`;
    let K = C.drawn.get(he);
    if (!K) {
      if (C.drawn.size >= 16) {
        for (const A of C.drawn.values()) for (const I of A) Z.deleteTexture(I);
        C.drawn.clear();
      }
      K = [
        ei(Z),
        ei(Z),
        ei(Z)
      ];
      for (const A of K)
        Z.bindTexture(Z.TEXTURE_2D, A), Z.texImage2D(Z.TEXTURE_2D, 0, Z.RGBA, ae, re, 0, Z.RGBA, Z.UNSIGNED_BYTE, null);
      C.drawn.set(he, K);
    }
    Z.activeTexture(Z.TEXTURE1), Z.bindTexture(Z.TEXTURE_2D, V(C)), Z.activeTexture(Z.TEXTURE0), Z.viewport(0, 0, ae, re), Z.scissor(0, 0, ae, re), Z.bindFramebuffer(Z.FRAMEBUFFER, C.frame);
    let oe = Se;
    const W = (A, I) => (Z.useProgram(A.program), Z.framebufferTexture2D(Z.FRAMEBUFFER, Z.COLOR_ATTACHMENT0, Z.TEXTURE_2D, I, 0), Z.bindTexture(Z.TEXTURE_2D, oe), oe = I, A.at), ce = W(C.bend, K[0]);
    Z.uniform2f(ce.size, ae, re), Z.uniform2f(ce.window, ...be), Z.uniform2f(ce.origin, ...He), Z.uniform1f(ce.scale, T), Z.uniform1f(ce.reach, Y * j), Z.uniform1f(ce.split, w), Z.drawArrays(Z.TRIANGLES, 0, 3);
    const xe = le * j;
    xe >= 0.2 && (Z.uniform2f(W(C.soften, K[1]).stride, xe / ae, 0), Z.drawArrays(Z.TRIANGLES, 0, 3), Z.uniform2f(W(C.soften, K[2]).stride, 0, xe / re), Z.drawArrays(Z.TRIANGLES, 0, 3)), Z.bindFramebuffer(Z.FRAMEBUFFER, null), Z.clearColor(0, 0, 0, 0), Z.clear(Z.COLOR_BUFFER_BIT), Z.useProgram(C.finish.program), Z.bindTexture(Z.TEXTURE_2D, oe), Z.uniform1f(C.finish.at.saturation, ne), Z.uniform1f(C.finish.at.gain, se), Z.uniform4f(C.finish.at.tint, ...j1(ge, me)), Z.drawArrays(Z.TRIANGLES, 0, 3), f.width !== ae || f.height !== re ? (f.width = ae, f.height = re) : m.clearRect(0, 0, ae, re), m.drawImage(C.canvas, 0, C.canvas.height - re, ae, re, 0, 0, ae, re);
  } }, O = {
    setActive(U) {
      U !== v && (v = U, v ? (L(), r.prepend(u), r.setAttribute("data-drawn", ""), c.lenses.add($), zs.add($), $.draw(Vd), Xd || (Xd = requestAnimationFrame(Wm))) : (u.remove(), r.removeAttribute("data-drawn"), c.lenses.delete($), zs.delete($)));
    },
    update() {
    },
    refit() {
      v && L();
    },
    destroy() {
      O.setActive(!1), S && E && E === _a && E.gl.deleteTexture(S), S = null, !c.lenses.size && (c.stop(), Yd.delete(o));
    }
  };
  return O;
}
const vs = {
  strength: 2,
  strengthProperty: "--lg-glass-bend",
  dispersion: 0.6,
  dispersionProperty: "--lg-glass-dispersion",
  depth: 0.3,
  maxDepth: 36,
  dome: 0,
  splay: 1,
  relative: !0,
  bezel: !0,
  paintsLight: !0
}, hl = (r, o, s) => Math.min(s, Math.max(o, r)), bs = 1.22, D1 = 0.5;
function U1({ width: r, height: o, radius: s, exponent: c = 2 }, u, f, m = [
  0,
  0,
  0,
  0
]) {
  const v = Math.max(1, Math.round(r * f)), h = Math.max(1, Math.round(o * f)), y = new Uint8ClampedArray(v * h * 4), w = r / 2, p = o / 2, x = hl(s, 0, Math.min(w, p)), S = 0.5 / f, E = {
    distance: 0,
    x: 0,
    y: 0
  }, R = 2 * bs + 2 / f;
  for (let z = 0; z < h; z++) {
    const L = (z + 0.5) / h * o - p, V = p - Math.abs(L), $ = V > R ? w - Math.max(R, V < x ? x : 0) : 0, O = $ > 0 ? Math.ceil((w - $) / r * v) : v, U = v - O;
    for (let C = 0; C < v; C++) {
      C === O && U > O && (C = U);
      const _ = (C + 0.5) / v * r - w;
      js(_, L, w, p, x, c, E);
      const j = -E.distance;
      if (j < -S || j > 2 * bs) continue;
      const J = Math.sign(_) * E.x, Y = Math.sign(L) * E.y, le = Math.abs(J + Y), P = Math.max(0, j) / (bs * Math.sqrt(Math.max(1, le))), de = hl((j + S) * f, 0, 1), me = hl((Math.min(D1, j + S) - Math.max(0, j - S)) * f, 0, 1), se = P < 1 ? u * Math.min(1, le) ** 1.5 * (1 - P ** 1.5) * de : 0, ne = m[3] * me * (1 - se), X = se + ne;
      if (X <= 0) continue;
      const ie = (z * v + C) * 4;
      for (let Z = 0; Z < 3; Z++) y[ie + Z] = Math.round((255 * se + m[Z] * ne) / X);
      y[ie + 3] = Math.round(255 * X);
    }
  }
  return {
    columns: v,
    rows: h,
    data: y
  };
}
function H1(r, o) {
  r.fillStyle = "#0000", r.fillStyle = o;
  const s = String(r.fillStyle);
  if (s.startsWith("#")) {
    const [v, h, y] = [
      1,
      3,
      5
    ].map((w) => parseInt(s.slice(w, w + 2), 16));
    return [
      v,
      h,
      y,
      1
    ];
  }
  const [c = 0, u = 0, f = 0, m = 1] = (s.match(/[\d.]+/g) ?? []).map(Number);
  return [
    c,
    u,
    f,
    m
  ];
}
const L1 = 0.31, B1 = 2.1, ys = 7;
function k1({ width: r, height: o, radius: s, exponent: c = 2 }, u, f) {
  const m = Math.max(1, Math.round(r * f)), v = Math.max(1, Math.round(o * f)), h = new Uint8ClampedArray(m * v * 4), y = r / 2, w = o / 2, p = hl(s, 0, Math.min(y, w)), x = 0.5 / f, S = {
    distance: 0,
    x: 0,
    y: 0
  }, E = ys + 2 / f;
  for (let R = 0; R < v; R++) {
    const z = (R + 0.5) / v * o - w;
    if (!(w - Math.abs(z) > E))
      for (let L = 0; L < m; L++) {
        js((L + 0.5) / m * r - y, z, y, w, p, c, S);
        const V = -S.distance;
        if (V < -x || V > ys) continue;
        const $ = S.y;
        if ($ <= 0) continue;
        const O = Math.max(0, V), U = O / bs, C = U < 1 ? 1 - U ** 1.5 : 0, _ = L1 * Math.exp(-O / B1) * (1 - O / ys), j = u * $ ** 3 * Math.max(C, _) * hl((V + x) * f, 0, 1);
        if (j <= 0) continue;
        const J = (R * m + L) * 4;
        h[J] = h[J + 1] = h[J + 2] = 255, h[J + 3] = Math.round(255 * j);
      }
  }
  return {
    columns: m,
    rows: v,
    data: h
  };
}
const gm = /* @__PURE__ */ new Map();
let os;
function $d(r, o, s, c) {
  const u = [
    r.width,
    r.height,
    r.radius,
    r.exponent ?? 2,
    o,
    s ?? "along",
    c
  ].join("|");
  let f = gm.get(u);
  if (!f) {
    const { columns: m, rows: v, data: h } = s ? U1(r, o, c, s) : k1(r, o, c), y = document.createElement("canvas");
    y.width = m, y.height = v;
    const w = y.getContext("2d", { willReadFrequently: !0 });
    if (!w) return;
    const p = w.createImageData(m, v);
    p.data.set(h), w.putImageData(p, 0, 0), f = y.toDataURL(), gm.set(u, f);
  }
  return f;
}
const q1 = 3, _d = 2;
function G1(r, o, s, c) {
  const u = hl(r.radius, 0, Math.min(r.width, r.height) / 2), f = 2 * (u + (s ? q1 : ys)) + _d, m = r.width > f, v = r.height > f;
  if (!m && !v) return $d(r, o, s, c);
  const h = {
    ...r,
    width: m ? Math.ceil(f) : r.width,
    height: v ? Math.ceil(f) : r.height,
    radius: u
  }, y = $d(h, o, s, c);
  if (!y) return;
  const w = (x, S, E) => {
    const R = E ? (S - _d) / 2 : x / 2, z = [[
      0,
      R,
      0,
      R
    ], [
      x - R,
      R,
      S - R,
      R
    ]];
    return E && z.push([
      R,
      x - 2 * R,
      R,
      _d
    ]), z;
  };
  let p = "";
  for (const [x, S, E, R] of w(r.width, h.width, m)) for (const [z, L, V, $] of w(r.height, h.height, v)) p += `<svg x='${x}' y='${z}' width='${S}' height='${L}' viewBox='${E} ${V} ${R} ${$}' preserveAspectRatio='none'><use href='#tile'/></svg>`;
  return "data:image/svg+xml," + encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='${r.width}' height='${r.height}'><defs><image id='tile' width='${h.width}' height='${h.height}' preserveAspectRatio='none' href='${y}'/></defs>${p}</svg>`);
}
const Wn = /* @__PURE__ */ new Map(), xs = /* @__PURE__ */ new WeakMap(), Y1 = 96;
function X1(r, o) {
  const s = () => {
    xs.get(r) === o && (xs.delete(r), r.hasAttribute("data-rim") && r.style.setProperty("--lg-rim", `url("${o}")`));
  };
  if (xs.set(r, o), r.style.getPropertyValue("--lg-rim") === `url("${o}")`) return s();
  let c = Wn.get(o);
  if (Wn.delete(o), Wn.set(o, c ?? (c = Object.assign(new Image(), { src: o }))), Wn.size > Y1 && Wn.delete(Wn.keys().next().value), c.complete) return s();
  (c.decode?.() ?? Promise.reject()).then(s, s);
}
function Zl(r, o = !1, s = !1) {
  const c = getComputedStyle(r), u = nn(r, c);
  if (os ?? (os = document.createElement("canvas").getContext("2d")), !u || !os) return;
  const f = parseFloat(c.getPropertyValue("--lg-rim-shine")), m = Number.isFinite(f) ? hl(f, 0, 1) : 0.13, v = c.getPropertyValue("--lg-rim-lit").trim() === "along" ? null : H1(os, c.getPropertyValue("--lg-edge").trim() || "transparent"), h = (o ? G1 : $d)(u, m, v, Math.min(devicePixelRatio || 1, 3));
  if (h) {
    if (s && r.hasAttribute("data-rim") && !ai()) return X1(r, h);
    xs.delete(r), r.style.setProperty("--lg-rim", `url("${h}")`), r.setAttribute("data-rim", "");
  }
}
function Im(r) {
  r.hasAttribute("data-rim") || Zl(r);
}
const V1 = /color$|^fill$|^stroke$|shadow$/, $1 = '[class^="lg-"], [class*=" lg-"]';
function Q1() {
  for (const r of document.getAnimations?.() ?? []) {
    const o = r.transitionProperty;
    !o || !V1.test(o) || r.effect?.target?.closest($1) && r.finish();
  }
}
const ss = /* @__PURE__ */ new Set();
let cs;
function Pm(r) {
  if (ss.add(r), !cs) {
    const o = () => {
      Q1(), ss.forEach((u) => u());
    }, s = new MutationObserver(o);
    s.observe(document.documentElement, {
      attributes: !0,
      attributeFilter: ["data-theme"],
      subtree: !0
    });
    const c = matchMedia("(prefers-color-scheme: dark)");
    c.addEventListener?.("change", o), cs = () => {
      s.disconnect(), c.removeEventListener?.("change", o);
    };
  }
  return () => {
    ss.delete(r), !ss.size && (cs?.(), cs = void 0);
  };
}
const Z1 = 100, K1 = 1e3, ev = 120;
let hm = -1 / 0, Md = 0;
const J1 = (r) => !!r.closest("dialog, [popover], .lg-menu-card, .lg-combobox-card");
function F1(r) {
  const o = r.getBoundingClientRect();
  return !(!o.width || !o.height || o.bottom <= 0 || o.right <= 0 || o.top >= innerHeight || o.left >= innerWidth);
}
function df(r, o, s, c, u, f = !1, m = !1) {
  let v, h = !1, y = !1;
  const w = () => {
    h = !0, o();
  }, p = (S) => {
    const E = setTimeout(() => {
      v = xr(S);
    }, ev);
    v = () => clearTimeout(E);
  }, x = new ResizeObserver(() => {
    if (c?.(), !h && y && !f) return;
    if (v?.(), h && u)
      return u(), p(o);
    const S = performance.now();
    S - hm > K1 && (hm = S, Md = 0);
    const E = !h && J1(r);
    if (!h && (m || !E && Md < Z1) && F1(r)) {
      v = void 0, h = !0, o(), Md += performance.now() - S;
      return;
    }
    if (!h && f && (y || E)) return p(w);
    y = !0, v = xr(w);
  });
  return x.observe(r), {
    refit: () => {
      h && o();
    },
    stop: () => {
      v?.(), x.disconnect();
      for (const S of s) r.style.removeProperty(S);
    }
  };
}
const pm = {
  refit() {
  },
  stop() {
  }
}, ai = () => /Chrom(?:e|ium)\//.test(navigator.userAgent), ii = "data-glisse-backdrop";
let Ns = null;
function Qd(r, o) {
  const s = [];
  let c = 0, u = 0;
  for (let f = 0; f <= r.length; f++) {
    const m = r[f] ?? "";
    if (m === "(") c++;
    else if (m === ")") c--;
    else {
      if (f < r.length && (c || !o.test(m))) continue;
      f > u && s.push(r.slice(u, f)), u = f + 1;
    }
  }
  return s;
}
function rl(r = "", o) {
  const s = Qd(r, /\s/);
  if (s.length > 1) {
    let v = 0, h = 1;
    for (const y of s) y === "+" || y === "-" ? h = y === "-" ? -1 : 1 : v += h * rl(y, o);
    return v;
  }
  const [, c, u] = /^(calc|min|max|clamp|)\((.*)\)$/.exec(r) ?? [];
  if (u === void 0) {
    const [, v, h] = /^(-?[\d.]+(?:e[+-]?\d+)?)(px|%)$/.exec(r) ?? [];
    return h ? +v * (h === "%" ? o / 100 : 1) : NaN;
  }
  if (!c || c === "calc") return rl(u, o);
  const [f = NaN, ...m] = Qd(u, /,/).map((v) => rl(v.trim(), o));
  return c === "clamp" ? Math.max(f, Math.min(m[0] ?? NaN, m[1] ?? NaN)) : Math[c](f, ...m);
}
const rr = (r) => Qd(r, /[\s,]/);
function W1(r, o, s) {
  const [, c, u = ""] = /^(inset|circle|ellipse|polygon)\((.*)\)/.exec(r) ?? [];
  let f = [];
  if (c === "inset") {
    const [m = "0px", v = m, h = m, y = v] = rr(u.split(/\s+round\s/)[0]);
    f = [
      rl(m, s),
      rl(v, o),
      rl(h, s),
      rl(y, o)
    ];
  } else if (c === "polygon") {
    const m = rr(u.replace(/^(?:nonzero|evenodd),/, "")), v = m.filter((y, w) => w % 2 === 0).map((y) => rl(y, o)), h = m.filter((y, w) => w % 2).map((y) => rl(y, s));
    f = [
      Math.min(...h),
      o - Math.max(...v),
      s - Math.max(...h),
      Math.min(...v)
    ];
  } else if (c) {
    const [m = "", v = "50% 50%"] = u.split(/\s*\bat\s+/), [h = NaN, y = NaN] = rr(v).map((x, S) => rl(x, S ? s : o)), [w = NaN, p = w] = c === "circle" ? [rl(rr(m)[0], Math.hypot(o, s) / Math.SQRT2)] : rr(m).map((x, S) => rl(x, S ? s : o));
    f = [
      y - p,
      o - h - w,
      s - y - p,
      h - w
    ];
  }
  return [
    0,
    1,
    2,
    3
  ].map((m) => Math.max(0, f[m]) || 0);
}
function I1(r) {
  let [o, s, c, u] = [
    1,
    0,
    0,
    1
  ];
  for (; r; r = r.parentElement) {
    const { transform: f = "", rotate: m = "", scale: v = "" } = getComputedStyle(r), h = f.slice(f.indexOf("(") + 1).split(",").map(parseFloat);
    let [y = 1, w = 0, p = 0, x = 1] = f.startsWith("matrix3d") ? [
      h[0],
      h[1],
      h[4],
      h[5]
    ] : f.startsWith("matrix") ? h : [];
    const [S = 1, E = S] = v.split(" ").map(parseFloat).filter(isFinite);
    [y, w, p, x] = [
      y * S,
      w * E,
      p * S,
      x * E
    ];
    const [, R, z] = /^(?:z |0 0 1 )?(-?[\d.]+(?:e[+-]?\d+)?)(deg|grad|rad|turn)$/.exec(m) ?? [];
    if (!z && /\d*[1-9]/.test(m)) return !1;
    const L = +(R ?? 0) * Math.PI / {
      deg: 180,
      grad: 200,
      rad: Math.PI,
      turn: 0.5
    }[z ?? "deg"], [V, $] = [Math.cos(L), Math.sin(L)];
    [y, w, p, x] = [
      V * y - $ * w,
      $ * y + V * w,
      V * p - $ * x,
      $ * p + V * x
    ], [o, s, c, u] = [
      y * o + p * s,
      w * o + x * s,
      y * c + p * u,
      w * c + x * u
    ];
  }
  return o > Math.abs(s) && u > Math.abs(c);
}
const P1 = /^(img|video|canvas|svg)$/i;
function tv(r) {
  const o = Ns?.get(r);
  if (o) return o;
  let { left: s, top: c, right: u, bottom: f } = r.getBoundingClientRect();
  for (let v = r; v && v !== document.documentElement; v = v.parentElement) {
    const h = getComputedStyle(v), y = h.clipPath && h.clipPath !== "none" ? h.clipPath : "", w = v === r ? "" : `${h.overflow} ${h.overflowX} ${h.overflowY} ${h.contain} ${h.contentVisibility}`, p = h.contentVisibility === "hidden" && (v !== r || P1.test(v.tagName));
    if (!y && !p && !/hidden|clip|auto|scroll|paint|strict|content/.test(w)) continue;
    p && (u = s);
    const x = v.getBoundingClientRect(), S = v.offsetWidth || x.width, E = v.offsetHeight || x.height;
    let R = W1(y, S, E);
    R.some(Boolean) && !I1(v) && (R = [
      0,
      0,
      0,
      0
    ]);
    const [z, L, V, $] = R.map((O, U) => O * ((U % 2 ? x.width / S : x.height / E) || 1));
    s = Math.max(s, x.left + $), c = Math.max(c, x.top + z), u = Math.min(u, x.right - L), f = Math.min(f, x.bottom - V);
  }
  const m = new DOMRect(s, c, Math.max(0, u - s), Math.max(0, f - c));
  return Ns?.set(r, m), m;
}
function Zd(r, o) {
  const s = tv(o);
  return s.left < r.right && s.right > r.left && s.top < r.bottom && s.bottom > r.top && s.left <= r.left + 1 && s.right >= r.right - 1 && s.top <= r.top + 1 && s.bottom >= r.bottom - 1;
}
const lv = (r) => {
  const o = r.parentElement;
  return o?.hasAttribute("data-lg-extent") ? o : null;
};
function Kd(r, o = r.getBoundingClientRect()) {
  const s = lv(r);
  if (!s) return o;
  const c = s.getBoundingClientRect(), u = Math.min(o.left, c.left), f = Math.min(o.top, c.top);
  return new DOMRect(u, f, Math.max(o.right, c.right) - u, Math.max(o.bottom, c.bottom) - f);
}
function av(r) {
  const o = Kd(r), s = (c) => !c.contains(r) && !r.contains(c) && !(c instanceof SVGElement && c.ownerSVGElement) && Zd(o, c);
  for (let c = r.parentElement; c && c !== document.documentElement; c = c.parentElement) {
    const u = [...c.querySelectorAll(`[${ii}]`)].find(s);
    if (u) return u;
  }
  return null;
}
const pr = /* @__PURE__ */ new Set();
let ti = 0;
function nv() {
  Ns = /* @__PURE__ */ new Map();
  for (const r of [...pr]) r();
  Ns = null, cancelAnimationFrame(ti), ti = pr.size ? requestAnimationFrame(nv) : 0;
}
function e2(r) {
  return pr.add(r), ti || (ti = requestAnimationFrame(nv)), () => {
    pr.delete(r), !pr.size && (cancelAnimationFrame(ti), ti = 0);
  };
}
const ws = /* @__PURE__ */ new Set();
let or, mr;
const tn = /* @__PURE__ */ new Map();
let sr = 0, zd;
const mm = (r) => [...r].some((o) => o instanceof Element && (o.hasAttribute(ii) || !!o.querySelector(`[${ii}]`))), iv = (r) => {
  if (r.offsetWidth !== void 0) return `${r.offsetWidth} ${r.offsetHeight}`;
  const { width: o, height: s } = r.getBoundingClientRect();
  return `${o} ${s}`;
}, vm = () => {
  for (const r of [...ws]) r();
};
function bm() {
  for (const r of [...tn.keys()])
    r.isConnected && r.hasAttribute(ii) || (mr.unobserve(r), tn.delete(r));
  for (const r of document.querySelectorAll(`[${ii}]`))
    tn.has(r) || r instanceof SVGElement && r.ownerSVGElement || (tn.set(r, iv(r)), mr.observe(r));
}
function ff(r) {
  return or || (or = new MutationObserver((o) => {
    sr || !o.some((s) => s.type === "attributes" || mm(s.addedNodes) || mm(s.removedNodes)) || (sr = requestAnimationFrame(() => {
      sr = 0, bm(), vm();
    }));
  }), or.observe(document.documentElement, {
    childList: !0,
    subtree: !0,
    attributes: !0,
    attributeFilter: [ii, Bd]
  }), mr = new ResizeObserver(() => {
    let o = !1;
    for (const [s, c] of tn) {
      const u = iv(s);
      u !== c && (tn.set(s, u), o = !0);
    }
    o && (clearTimeout(zd), zd = setTimeout(vm, ev));
  }), bm()), ws.add(r), () => {
    ws.delete(r), !ws.size && (or?.disconnect(), or = void 0, mr?.disconnect(), mr = void 0, tn.clear(), cancelAnimationFrame(sr), clearTimeout(zd), sr = 0);
  };
}
const li = /* @__PURE__ */ new Map();
let Jd = 0;
function rv() {
  for (const r of li.values()) r.values().next().value?.update();
  Jd = li.size ? requestAnimationFrame(rv) : 0;
}
function t2(r, o) {
  const s = c1(o);
  s || cm();
  const c = () => {
    const h = Us(r, o, vs);
    let y = li.get(o);
    return y || li.set(o, y = /* @__PURE__ */ new Set()), y.add(h), Jd || (Jd = requestAnimationFrame(rv)), {
      setActive: h.setActive,
      update: h.update,
      refit: h.refit,
      destroy() {
        const w = li.get(o);
        w?.delete(h), w && !w.size && li.delete(o), h.destroy();
      }
    };
  }, u = () => cm() ? O1(r, o, vs) : c(), f = s ? Qm(r, o, vs, { instead: u }) : u();
  let m = !1;
  s && r.offsetWidth && (m = !0, f.setActive(!0));
  const v = df(r, () => {
    if (Zl(r), m) return f.refit();
    m = !0, f.setActive(!0);
  }, ["--lg-rim"], () => Im(r), () => Zl(r, !0));
  return {
    refit: v.refit,
    stop: () => {
      v.stop(), f.destroy();
    }
  };
}
const l2 = 8e4;
function a2(r) {
  for (let o = r.parentElement; o; o = o.parentElement) {
    if (o.classList.contains("lg-glass")) return o;
    if (o.hasAttribute("popover") || o.matches("dialog, .lg-menu-card, .lg-combobox-card, .lg-context-menu-card")) return null;
  }
  return null;
}
function Al(r, o = !1, s = !0) {
  const c = N.useRef(null);
  yr(() => {
    const u = r.current;
    u && (o ? Fd(u, s && ai()) : (u.toggleAttribute("data-within", !!a2(u)), Zl(u)));
  }, [
    r,
    o,
    s
  ]), yr(() => {
    const u = r.current;
    if (!u) return;
    if (o) {
      const Y = ov(u, s);
      return c.current = () => Fd(u, s && ai()), () => {
        c.current = null, Y();
      };
    }
    let f = 0, m = 0;
    const v = lv(u) ?? u, h = (Y) => Y ? t2(u, Y) : df(u, () => {
      Zl(u), s && !Nl(u) && ai() && v.offsetWidth * v.offsetHeight <= l2 ? (Wx(u, vs, v), f = v.offsetWidth, m = v.offsetHeight) : (u.style.removeProperty("--lg-filter"), f = m = 0);
    }, ["--lg-filter", "--lg-rim"], () => Im(u), () => {
      Zl(u, !0), f && (u.offsetWidth > f + 1 || u.offsetHeight > m + 1) && (u.style.removeProperty("--lg-filter"), f = m = 0);
    }, !0, v !== u), y = () => s && !Nl(u) && !u.hasAttribute("data-within") && !u.closest("dialog[data-over]") ? av(u) : null;
    let w = null, p = null, x = pm, S = !1, E, R = [];
    const z = () => {
      const Y = w ?? p, le = Kd(u), P = tv(Y), de = [
        le.x,
        le.y,
        le.width,
        le.height,
        P.x,
        P.y,
        P.width,
        P.height
      ];
      if (!de.every((me, se) => me === R[se])) {
        if (R = de, !w && !Y.getClientRects().length) return p = null, void L(null);
        Zd(le, Y) !== !!w && V();
      }
    }, L = (Y) => {
      w && C.unobserve(w), p = Y ? null : w ?? p, (!p?.isConnected || Nl(u)) && (p = null), w = Y, w && C.observe(w), R = [], w ?? p ? E ?? (E = e2(z)) : E = void E?.();
    }, V = () => {
      const Y = y();
      if (Y === w && !S) return void (p && !p.isConnected && L(w));
      S = !1, x.stop(), L(Y), x = h(Y), Zl(u);
    }, $ = u.getBoundingClientRect();
    let O = !1, U = 0;
    const C = new ResizeObserver(() => {
      const Y = u.getBoundingClientRect(), le = !O && !w && (Y.left !== $.left || Y.top !== $.top || Y.width !== $.width || Y.height !== $.height);
      le && (O = !0), w && !Zd(Kd(u, Y), w) && (x.stop(), x = pm, L(null), S = !0, Zl(u)), (le || S) && (cancelAnimationFrame(U), U = requestAnimationFrame(V));
    });
    L(y()), x = h(w), c.current = () => x.refit(), C.observe(u);
    const _ = Pm(() => Zl(u, !1, !0));
    let j = Nl(u);
    const J = ff(() => {
      V(), j !== Nl(u) && (j = !j, x.refit());
    });
    return () => {
      c.current = null, C.disconnect(), cancelAnimationFrame(U), _(), J(), E?.(), x.stop(), u.removeAttribute("data-rim");
    };
  }, [
    r,
    o,
    s
  ]), N.useEffect(() => c.current?.());
}
const ym = [
  "--lg-filter",
  "--lg-rim",
  "--lg-rim-bright"
];
function ov(r, o) {
  const s = o ? ym : ym.filter((v) => v !== "--lg-filter"), c = () => Fd(r, o && ai()), u = df(r, c, s, () => r.style.getPropertyValue("--lg-rim") || c());
  if (!o) return u.stop;
  let f = Nl(r);
  const m = ff(() => {
    f !== Nl(r) && (f = !f, u.refit());
  });
  return () => {
    m(), u.stop();
  };
}
const Nd = /* @__PURE__ */ new Map();
function n2(r, o) {
  const s = /* @__PURE__ */ new Float32Array(128);
  let c = 0;
  for (let u = 0; u < s.length; u++) {
    const f = Math.max(1e-3, u / (s.length - 1)), m = (1 - (1 - f) ** 4) ** 0.25, v = Math.atan((1 - f) ** 3 / m ** 3), h = Math.asin(Math.sin(v) / 1.5);
    s[u] = Math.tan(v - h) * (o + m * r), c = Math.max(c, s[u]);
  }
  return {
    samples: s,
    maximum: c
  };
}
function i2({ width: r, height: o, radius: s, exponent: c = 2 }) {
  const u = Math.min(devicePixelRatio || 1, 2), f = hl(Math.min(r, o) * 0.12, 4, 10), { samples: m, maximum: v } = n2(f, hl(Math.min(r, o) * 0.2, 8, 24)), h = document.createElement("canvas");
  h.width = Math.ceil(r * u), h.height = Math.ceil(o * u);
  const y = h.getContext("2d", { willReadFrequently: !0 }), w = y.createImageData(h.width, h.height), p = y.createImageData(h.width, h.height), x = y.createImageData(h.width, h.height), S = {
    distance: 0,
    x: 0,
    y: 0
  };
  for (let z = 0; z < h.height; z++) for (let L = 0; L < h.width; L++) {
    const V = (L + 0.5) * r / h.width - r / 2, $ = (z + 0.5) * o / h.height - o / 2;
    js(V, $, r / 2, o / 2, s, c, S);
    const O = -S.distance, U = S.x * Math.sign(V), C = S.y * Math.sign($);
    let _ = 0;
    if (O >= 0 && O < f) {
      const de = O / f * (m.length - 1), me = Math.floor(de), se = m[me];
      _ = se + (m[Math.min(me + 1, m.length - 1)] - se) * (de - me);
    }
    const j = (z * h.width + L) * 4;
    w.data[j] = Math.round(127.5 + U * _ / v * 127.5), w.data[j + 1] = Math.round(127.5 + C * _ / v * 127.5), w.data[j + 2] = 128, w.data[j + 3] = 255;
    const J = -(U + C) * Math.SQRT1_2, Y = Math.max(J, 0) ** 3, le = Math.max(-J, 0) ** 3;
    p.data[j] = p.data[j + 1] = p.data[j + 2] = 255;
    let P = 0;
    if (O >= 0) {
      const de = [
        0.18,
        0.42,
        0.66
      ].map((X) => Math.exp(-(((O - X) / 0.22) ** 2))), me = Math.max(...de);
      P = me * (0.06 + 0.8 * Y + 0.35 * le) * 0.85;
      for (let X = 0; X < 3; X++) p.data[j + X] = Math.round(255 * (0.65 + 0.35 * (me ? de[X] / me : 0)));
      const se = [
        0.4,
        0.5,
        0.6
      ].map((X) => Math.exp(-(((O - X) / 0.4) ** 2))), ne = Math.max(...se);
      for (let X = 0; X < 3; X++) x.data[j + X] = Math.round(255 * (0.85 + 0.15 * (ne ? se[X] / ne : 0)));
      x.data[j + 3] = Math.round(hl(ne * (0.55 + 0.3 * Y + 0.15 * le), 0, 1) * 255);
    }
    p.data[j + 3] = Math.round(hl(P, 0, 1) * 255);
  }
  y.putImageData(w, 0, 0);
  const E = h.toDataURL();
  y.putImageData(p, 0, 0);
  const R = h.toDataURL();
  return y.putImageData(x, 0, 0), {
    displacement: E,
    highlight: R,
    brightHighlight: h.toDataURL(),
    scale: v * 2
  };
}
function r2(r) {
  const { width: o, height: s } = r, c = [
    o,
    s,
    r.radius,
    r.exponent ?? 2
  ].join("-"), u = Nd.get(c);
  if (u) return u;
  const { displacement: f, highlight: m, brightHighlight: v, scale: h } = i2(r), y = `glisse-selection-${Nd.size}`, w = {
    x: 0,
    y: 0,
    width: o,
    height: s
  }, p = je("filter", {
    id: y,
    ...w,
    filterUnits: "userSpaceOnUse",
    primitiveUnits: "userSpaceOnUse",
    "color-interpolation-filters": "sRGB"
  });
  p.append(je("feImage", {
    href: f,
    ...w,
    preserveAspectRatio: "none",
    result: "field"
  }));
  for (const [S, E, R] of [
    [
      "r",
      1.035,
      "1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0"
    ],
    [
      "g",
      1,
      "0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0"
    ],
    [
      "b",
      0.965,
      "0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0"
    ]
  ]) p.append(je("feDisplacementMap", {
    in: "SourceGraphic",
    in2: "field",
    scale: h * E,
    xChannelSelector: "R",
    yChannelSelector: "G",
    result: `${S}-ray`
  }), je("feColorMatrix", {
    in: `${S}-ray`,
    type: "matrix",
    values: R,
    result: S
  }));
  p.append(je("feComposite", {
    in: "r",
    in2: "g",
    operator: "arithmetic",
    k2: 1,
    k3: 1,
    result: "rg"
  }), je("feComposite", {
    in: "rg",
    in2: "b",
    operator: "arithmetic",
    k2: 1,
    k3: 1
  })), wr().append(p);
  const x = {
    filter: `url("#${y}")`,
    rim: `url("${m}")`,
    brightRim: `url("${v}")`
  };
  return Nd.set(c, x), x;
}
function Fd(r, o) {
  const s = nn(r);
  if (!s) return;
  const { filter: c, rim: u, brightRim: f } = r2(s);
  o && Nl(r) ? r.style.removeProperty("--lg-filter") : o && r.style.setProperty("--lg-filter", c), r.style.setProperty("--lg-rim", u), r.style.setProperty("--lg-rim-bright", f);
}
const gr = [];
let vr = null;
const Ad = (r) => {
  vr === r && (vr = null, gr.shift()?.());
}, xm = 300, wm = 2400, In = /* @__PURE__ */ new Map(), Rd = /* @__PURE__ */ new WeakMap();
let o2 = 0;
function Hs(r, o = r) {
  const s = av(r);
  s && !Rd.has(s) && Rd.set(s, ++o2);
  const c = r.getBoundingClientRect(), u = (f, m) => m ? (f / m).toFixed(1) : "1.0";
  return [
    r.className,
    r.dataset.variant ?? "",
    "destructive" in r.dataset ? "destructive" : "",
    "tint" in r.dataset ? r.style.getPropertyValue("--lg-tint") : "",
    r.closest("[data-theme]")?.dataset.theme ?? "",
    Math.round(o.getBoundingClientRect().height),
    u(c.width, r.offsetWidth),
    u(c.height, r.offsetHeight),
    s ? Rd.get(s) : 0
  ].join("|");
}
function Sr(r, o, s, c) {
  let u = () => {
  }, f = 0, m = xm, v = -1 / 0, h = !1, y = null, w = !1;
  const p = (_) => {
    y = _, In.set(_, (In.get(_) ?? 0) + 1);
  }, x = () => {
    if (y === null) return;
    const _ = In.get(y) - 1;
    _ ? In.set(y, _) : In.delete(y), y = null;
  }, S = () => {
    vr = S, u = $x(() => {
      const _ = s();
      if (In.has(_))
        return p(_), Ad(S);
      w = !0, r((j) => {
        w = !1, j && p(_), Ad(S);
      });
    });
  }, E = () => {
    h = !1, vr ? gr.push(S) : S();
  }, R = () => {
    w = !1, clearTimeout(f), u(), o();
    const _ = gr.indexOf(S);
    _ >= 0 && gr.splice(_, 1), Ad(S);
  }, z = () => {
    R(), x();
    const _ = performance.now();
    h || (m = _ - v > 4 * wm ? xm : Math.min(m * 2, wm)), v = _, h = !0, f = window.setTimeout(E, m);
  }, L = () => document.hidden || z();
  document.addEventListener("visibilitychange", L);
  const V = () => {
    w && (R(), E());
  }, $ = [
    ff(z),
    Pm(z),
    Yx(V)
  ];
  E();
  let O = !1;
  const U = () => {
    O = !0, R(), x(), document.removeEventListener("visibilitychange", L), $.forEach((_) => _());
  }, C = () => {
    O || y !== null || h || vr === S || gr.includes(S) || E();
  };
  if (c && typeof ResizeObserver < "u") {
    let _ = !rn(c);
    const j = new ResizeObserver(() => {
      const J = !rn(c);
      J && !_ && C(), _ = J;
    });
    j.observe(c), $.push(() => j.disconnect());
  }
  return Object.assign(U, { retry: C });
}
const Ia = {
  grow: 6,
  press: [417.6, 29.2],
  release: [230, 23.7]
}, s2 = {
  grow: 15,
  press: [515, 27.3],
  release: [250, 11.8]
}, Sm = 20, Wd = (r) => getComputedStyle(r).getPropertyValue("--lg-press-stretch").trim() !== "none", c2 = 120;
function Ls(r, o = !0) {
  N.useEffect(() => {
    const s = r.current;
    if (!s || !o) return;
    const c = [
      1,
      1,
      0,
      0
    ], u = () => {
      s.style.scale = `${c[0]} ${c[1]}`, s.style.translate = `${c[2]}px ${c[3]}px`;
    }, f = c.map((C, _) => Ft(C, ...Ia.release, (j) => {
      c[_] = j, u();
    }));
    let m = null;
    const v = (C, [_, j]) => {
      f.forEach((J, Y) => {
        J.tune(_, j), J.set(C[Y] ?? 0);
      });
    }, h = (C) => {
      if (!m) return;
      const { box: _, feel: j } = m;
      s.style.setProperty("--lg-x", `${(C.clientX - _.left) / _.width * 100}%`), s.style.setProperty("--lg-y", `${(C.clientY - _.top) / _.height * 100}%`);
      const { width: J, height: Y } = _, le = 1 + j.grow / Math.max(J, Y), P = J / Y, de = (C.clientX - m.x) / P, me = C.clientY - m.y, se = Math.hypot(de, me);
      if (!se || !m.stretches) return v([
        le,
        le,
        0,
        0
      ], j.press);
      const ne = de / se, X = me / se, ie = 1 - 1 / (1 + se / Y / (5 * P)), Z = 1 + 6 / Y * ie * Math.abs(Math.abs(ne) - Math.abs(X)), ge = Math.abs(ne) > Math.abs(X);
      v([
        le * (ge ? Z : 1 / Z),
        le * (ge ? 1 / Z : Z),
        ne * 8 * ie,
        X * 8 * ie
      ], j.press);
    }, y = (C) => {
      C.pointerId === m?.id && h(C);
    }, w = (C) => {
      if (C && C.pointerId !== m?.id) return;
      const _ = m?.feel ?? Ia;
      m = null, delete s.dataset.pressed, window.removeEventListener("pointermove", y), window.removeEventListener("pointerup", w), window.removeEventListener("pointercancel", w), v([
        1,
        1,
        0,
        0
      ], _.release);
    }, p = (C) => {
      !C.isPrimary || C.button !== 0 || m || s.matches(":disabled, [aria-disabled='true']") || (S(), m = {
        id: C.pointerId,
        x: C.clientX,
        y: C.clientY,
        box: s.getBoundingClientRect(),
        feel: C.pointerType === "mouse" ? Ia : s2,
        stretches: Wd(s)
      }, s.dataset.pressed = "", window.addEventListener("pointermove", y), window.addEventListener("pointerup", w), window.addEventListener("pointercancel", w), h(C));
    };
    let x = null;
    const S = () => {
      x && (clearTimeout(x.timer), delete x.at.dataset.pressed, x = null, window.removeEventListener("keyup", E), !m && (delete s.dataset.pressed, v([
        1,
        1,
        0,
        0
      ], Ia.release)));
    }, E = (C) => {
      !x || C && C.key !== x.key || (clearTimeout(x.timer), x.timer = window.setTimeout(S, Math.max(0, c2 - (performance.now() - x.since))));
    }, R = (C) => {
      if (C.repeat || x || m || C.metaKey || C.ctrlKey || C.altKey || C.key !== "Enter" && C.key !== " ") return;
      const _ = C.target.closest("button, a[href], [role='button']");
      if (!_ || !s.contains(_) || _.matches(":disabled, [aria-disabled='true']") || C.key === " " && _.tagName === "A") return;
      const j = s.getBoundingClientRect(), J = _.getBoundingClientRect();
      s.style.setProperty("--lg-x", `${(J.left + J.width / 2 - j.left) / j.width * 100}%`), s.style.setProperty("--lg-y", `${(J.top + J.height / 2 - j.top) / j.height * 100}%`), s.dataset.pressed = "", _.dataset.pressed = "";
      const Y = 1 + Ia.grow / Math.max(j.width, j.height, 1);
      v([
        Y,
        Y,
        0,
        0
      ], Ia.press), x = {
        key: C.key,
        at: _,
        since: performance.now(),
        timer: 0
      }, window.addEventListener("keyup", E);
    }, z = () => {
      w(), S();
    };
    let L = null, V = 0;
    const $ = () => {
      cancelAnimationFrame(V), L?.remove(), L = null;
    }, O = Sr((C) => {
      if (oi() || m || s.matches(":disabled") || rn(s)) return C();
      const { width: _, height: j } = s.getBoundingClientRect(), J = Wd(s);
      L = cf(s), L.dataset.pressed = "", L.style.setProperty("--lg-x", "50%"), L.style.setProperty("--lg-y", "50%");
      let Y = 0;
      V = requestAnimationFrame(function le() {
        if (!L) return;
        if (Y === Sm)
          return $(), C(!0);
        const P = ++Y / Sm, de = 1 + Ia.grow / Math.max(_, j, 1) * Math.min(1, 2 * P), me = J ? Math.max(0, 2 * P - 1) : 0, se = 1 + 3 / Math.max(j, 1) * me;
        L.style.scale = `${de * se} ${de / se}`, L.style.translate = `${4.5 * me}px 0px`, V = requestAnimationFrame(le);
      });
    }, $, () => `press|${Hs(s)}`, s), U = new MutationObserver(() => s.matches(":disabled") || O.retry());
    U.observe(s, { attributeFilter: ["disabled"] });
    for (let C = s.closest("fieldset"); C; C = C.parentElement?.closest("fieldset") ?? null) U.observe(C, { attributeFilter: ["disabled"] });
    return s.addEventListener("pointerdown", p), s.addEventListener("keydown", R), s.addEventListener("focusout", E), window.addEventListener("blur", z), () => {
      w(), S(), O(), U.disconnect(), f.forEach((C) => C.stop()), s.removeEventListener("pointerdown", p), s.removeEventListener("keydown", R), s.removeEventListener("focusout", E), window.removeEventListener("blur", z), s.style.removeProperty("scale"), s.style.removeProperty("translate");
    };
  }, [r, o]);
}
const u2 = [
  0,
  1,
  2,
  3,
  4,
  5,
  6,
  7
], Id = /* @__PURE__ */ N.forwardRef(function({ size: o, className: s, ...c }, u) {
  return /* @__PURE__ */ g.jsx("span", {
    ref: u,
    role: "progressbar",
    "aria-label": c["aria-labelledby"] ? void 0 : "Loading",
    className: it("lg-spinner", s),
    "data-size": o,
    ...c,
    children: u2.map((f) => /* @__PURE__ */ g.jsx("span", { "aria-hidden": !0 }, f))
  });
}), Cd = (r) => parseFloat(getComputedStyle(r).width) || r.offsetWidth, Me = /* @__PURE__ */ N.forwardRef(function({ icon: o, variant: s = "glass", destructive: c, tint: u, loading: f, size: m, children: v, className: h, style: y, type: w = "button", onClick: p, ...x }, S) {
  const E = N.useRef(null);
  N.useImperativeHandle(S, () => E.current), Ls(E), Al(E);
  const R = o == null && v != null, [z, L] = N.useState(f ? "in" : null);
  f && z !== "in" ? L("in") : !f && z === "in" && L(R ? "out" : null), z && (o = /* @__PURE__ */ g.jsx(Id, {
    size: "sm",
    "aria-hidden": !0,
    className: "lg-button-spinner",
    "data-slide": R ? "" : void 0
  }));
  const V = N.useRef(null), $ = N.useRef(""), O = N.useRef(null), U = N.useRef(null), C = [
    v,
    o,
    f,
    m,
    z
  ];
  E.current && O.current?.some((j, J) => j !== C[J]) && !E.current.hasAttribute("data-morphing") && (U.current = Cd(E.current)), N.useEffect(() => {
    const j = E.current, J = () => {
      j.removeAttribute("data-morphing"), j.style.width = $.current;
    }, Y = {
      spun: 1,
      goal: 0,
      spin: Ft(1, 600, 46, (le) => {
        le === Y.spun ? (j.style.removeProperty("--lg-spin"), le || L((P) => P === "out" ? null : P)) : j.style.setProperty("--lg-spin", String(Math.min(1, Math.max(0, le))));
      }),
      width: Ft(0, 600, 46, (le) => {
        le === Y.goal ? J() : j.style.width = `${le}px`;
      })
    };
    return V.current = Y, () => {
      Y.spin.stop(), Y.width.stop(), j.style.removeProperty("--lg-spin"), j.hasAttribute("data-morphing") && J(), V.current = null;
    };
  }, []);
  const _ = N.useRef(z);
  return yr(() => {
    const j = V.current, J = _.current;
    _.current = z, !(!j || J === z || !z) && (j.spun = z === "in" ? 1 : 0, J === null && j.spin.set(0, !0), j.spin.set(j.spun));
  }, [z]), yr(() => {
    const j = E.current, J = V.current, Y = U.current, le = O.current === null;
    if (O.current = C, U.current = null, !J || le || Y === null && !j.hasAttribute("data-morphing")) return;
    const P = j.hasAttribute("data-morphing"), de = P ? Cd(j) : Y;
    P ? j.style.width = $.current : $.current = j.style.width;
    const me = j.style.getPropertyValue("--lg-spin");
    z && j.style.setProperty("--lg-spin", z === "out" ? "0" : "1");
    const se = Cd(j);
    if (me ? j.style.setProperty("--lg-spin", me) : j.style.removeProperty("--lg-spin"), !se || !de || de === se) {
      P && (J.goal = se, J.width.set(se, !0));
      return;
    }
    j.setAttribute("data-morphing", ""), j.style.width = `${de}px`, J.goal = se, P || J.width.set(de, !0), J.width.set(se);
  }, [
    v,
    o,
    f,
    m,
    z
  ]), /* @__PURE__ */ g.jsxs("button", {
    ref: E,
    type: w,
    className: it("lg-glass lg-button", h),
    "data-icon": o == null ? void 0 : v == null ? "only" : "",
    "data-variant": s === "glass" ? void 0 : s,
    "data-destructive": c ? "" : void 0,
    "data-tint": u ? "" : void 0,
    "data-size": m,
    "data-loading": f ? "" : void 0,
    "aria-busy": f || void 0,
    "aria-disabled": f || void 0,
    onClick: f ? (j) => j.preventDefault() : p,
    style: u ? {
      ...y,
      "--lg-tint": u
    } : y,
    ...x,
    children: [o, v]
  });
});
function Er(r, o, s) {
  const [c, u] = N.useState(o), f = r !== void 0, m = N.useRef(s);
  N.useEffect(() => {
    m.current = s;
  });
  const v = N.useCallback((h) => {
    f || u(h), m.current?.(h);
  }, [f]);
  return [f ? r : c, v];
}
const gl = /* @__PURE__ */ N.forwardRef(function({ value: o, defaultValue: s = "", onValueChange: c, icon: u, trailing: f, clearable: m, size: v, className: h, style: y, ...w }, p) {
  const x = N.useRef(null), S = N.useRef(null), [E, R] = Er(o, s, c), z = N.useRef(!1);
  return N.useImperativeHandle(p, () => S.current), Al(x), /* @__PURE__ */ g.jsxs("div", {
    ref: x,
    className: it("lg-glass lg-input", h),
    style: y,
    "data-size": v,
    onPointerDownCapture: () => z.current = !0,
    onFocus: (L) => {
      L.target === S.current && x.current?.toggleAttribute("data-focus-ring", !z.current), z.current = !1;
    },
    onBlur: (L) => {
      L.target === S.current && x.current?.removeAttribute("data-focus-ring"), z.current = !1;
    },
    onMouseDown: (L) => {
      const V = L.target;
      V === S.current || V.closest("button") || (L.preventDefault(), S.current?.focus());
    },
    children: [
      u == null ? null : /* @__PURE__ */ g.jsx("span", {
        className: "lg-input-icon",
        children: u
      }),
      /* @__PURE__ */ g.jsx("input", {
        ref: S,
        value: E,
        onChange: (L) => R(L.currentTarget.value),
        ...w
      }),
      f == null || f === !1 ? null : /* @__PURE__ */ g.jsx("span", {
        className: "lg-input-trailing",
        children: f
      }),
      (m ?? w.type === "search") && E && !w.disabled ? /* @__PURE__ */ g.jsx("button", {
        type: "button",
        className: "lg-input-clear",
        "aria-label": "Clear",
        onPointerDown: (L) => L.preventDefault(),
        onClick: () => {
          R(""), S.current?.focus();
        },
        children: /* @__PURE__ */ g.jsx("svg", {
          viewBox: "0 0 16 16",
          fill: "currentColor",
          fillRule: "evenodd",
          "aria-hidden": !0,
          children: /* @__PURE__ */ g.jsx("path", { d: "M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1ZM8.00 8.99 9.80 10.79 10.79 9.80 8.99 8.00 10.79 6.20 9.80 5.21 8.00 7.01 6.20 5.21 5.21 6.20 7.01 8.00 5.21 9.80 6.20 10.79Z" })
        })
      }) : null
    ]
  });
});
function d2({ at: r }) {
  return Al(r), /* @__PURE__ */ g.jsx("span", {
    ref: r,
    className: "lg-glass lg-menu-surface",
    "aria-hidden": !0
  });
}
function f2({ items: r, plate: o }) {
  const s = r.some((c) => c !== "separator" && c.icon != null);
  return /* @__PURE__ */ g.jsxs(g.Fragment, { children: [/* @__PURE__ */ g.jsx("span", {
    ref: o,
    className: "lg-menu-plate",
    "aria-hidden": !0
  }), r.map((c, u) => c === "separator" ? /* @__PURE__ */ g.jsx("div", {
    role: "separator",
    className: "lg-menu-separator"
  }, u) : /* @__PURE__ */ g.jsxs("button", {
    type: "button",
    role: "menuitem",
    className: "lg-menu-item",
    "data-index": u,
    "data-destructive": c.destructive ? "" : void 0,
    disabled: c.disabled,
    children: [s && /* @__PURE__ */ g.jsx("span", {
      className: "lg-menu-icon",
      "aria-hidden": !0,
      children: c.icon
    }), c.label]
  }, u))] });
}
const g2 = (r) => [...r.childNodes].filter((o) => !(o instanceof Element && o.classList.contains("lg-menu-icon"))).map((o) => o.textContent).join("").trim().toLowerCase(), h2 = 1e3, Em = (r) => Math.sign(r) * 7 * (1 - Math.exp(-Math.abs(r) * 0.12 / 7));
function p2(r, o) {
  let s = null;
  return (c) => {
    if (s === c) return;
    const u = !s;
    if (s = c, !c) {
      delete r.dataset.scrubbing, o.style.opacity = "0";
      return;
    }
    r.dataset.scrubbing = "", o.style.width = `${c.offsetWidth}px`, o.style.height = `${c.offsetHeight}px`, u && (o.style.transition = "none"), o.style.transform = `translate(${c.offsetLeft}px, ${c.offsetTop}px)`, o.style.opacity = "1", u && (o.offsetWidth, o.style.transition = "");
  };
}
function m2(r, o, s) {
  const c = () => [...r.querySelectorAll(".lg-menu-item:not(:disabled)")], u = {
    scale: 1,
    x: 0,
    y: 0
  }, f = () => {
    r.style.scale = String(u.scale), r.style.translate = `${u.x}px ${u.y}px`;
  }, m = Ft(1, 650, 36, (O) => {
    u.scale = O, f();
  }), v = Ft(0, 600, 30, (O) => {
    u.x = O, f();
  }), h = Ft(0, 600, 30, (O) => {
    u.y = O, f();
  });
  let y = null, w = 0, p = "", x = -1 / 0;
  const S = (O, U) => {
    const C = document.elementFromPoint(O, U)?.closest(".lg-menu-item");
    return C && !C.disabled && r.contains(C) ? C : null;
  }, E = (O) => {
    !O.isPrimary || O.button !== 0 || (y = {
      id: O.pointerId,
      x: O.clientX,
      y: O.clientY,
      stretches: Wd(r)
    }, r.setPointerCapture(O.pointerId), r.dataset.pressed = "", m.set(1 + 5 / Math.max(r.offsetWidth, r.offsetHeight, 200)), o(S(O.clientX, O.clientY)));
  }, R = (O) => {
    if (!y) {
      const U = O.pointerType === "mouse" ? S(O.clientX, O.clientY) : null;
      U && o(U);
      return;
    }
    O.pointerId === y.id && (o(S(O.clientX, O.clientY)), y.stretches && (v.set(Em(O.clientX - y.x), !0), h.set(Em(O.clientY - y.y), !0)));
  }, z = (O) => {
    if (O.pointerId !== y?.id) return;
    const U = O.type === "pointerup" ? S(O.clientX, O.clientY) : null;
    o(null), y = null, delete r.dataset.pressed, m.set(1), v.set(0), h.set(0), w = performance.now() + 500, U?.click();
  }, L = (O) => {
    !y && O.pointerType === "mouse" && o(null);
  }, V = (O) => {
    const U = O.target.closest(".lg-menu-item");
    !U || O.detail !== 0 && performance.now() < w || s.choose(Number(U.dataset.index));
  }, $ = (O) => {
    if (O.key === "Escape")
      O.preventDefault(), s.close(!0);
    else if (O.key === "Tab") s.close(!1);
    else if ([
      "ArrowDown",
      "ArrowUp",
      "Home",
      "End"
    ].includes(O.key)) {
      O.preventDefault(), y || o(null);
      const U = c(), C = U.indexOf(document.activeElement);
      U[O.key === "Home" || C < 0 && O.key === "ArrowDown" ? 0 : O.key === "End" || C < 0 ? U.length - 1 : (C + (O.key === "ArrowDown" ? 1 : -1) + U.length) % U.length]?.focus();
    } else if (O.key.length === 1 && !O.ctrlKey && !O.metaKey && !O.altKey) {
      const U = performance.now();
      if (U - x > h2 && (p = ""), O.key === " " && !p) return;
      O.preventDefault(), p += O.key.toLowerCase(), x = U;
      const C = [...p].every((le) => le === p[0]), _ = C ? p[0] : p, j = c(), J = j.indexOf(document.activeElement) + (C ? 1 : 0), Y = j.map((le, P) => j[(J + P + j.length) % j.length]).find((le) => g2(le).startsWith(_));
      if (!Y) return;
      y || o(null), Y.focus();
    }
  };
  return r.addEventListener("pointerdown", E), r.addEventListener("pointermove", R), r.addEventListener("pointerleave", L), r.addEventListener("pointerup", z), r.addEventListener("pointercancel", z), r.addEventListener("lostpointercapture", z), r.addEventListener("click", V), r.addEventListener("keydown", $), () => {
    [
      m,
      v,
      h
    ].forEach((O) => O.stop()), r.removeEventListener("pointerdown", E), r.removeEventListener("pointermove", R), r.removeEventListener("pointerleave", L), r.removeEventListener("pointerup", z), r.removeEventListener("pointercancel", z), r.removeEventListener("lostpointercapture", z), r.removeEventListener("click", V), r.removeEventListener("keydown", $);
  };
}
const Tm = 12, Sa = 8, v2 = 500, b2 = 10, us = (r) => Math.min(1, Math.max(0, r));
N.forwardRef(function({ items: o, "aria-label": s, disabled: c = !1, onOpenChange: u, className: f, children: m, onContextMenu: v, ...h }, y) {
  const [w, p] = N.useState("closed"), [x, S] = N.useState(0), E = N.useRef(null), R = N.useRef(null), z = N.useRef(null), L = N.useRef(null), V = N.useRef(null), $ = N.useRef(null), O = N.useRef({
    x: 0,
    y: 0,
    keys: !1
  }), U = N.useRef(null), C = N.useRef(-1 / 0), _ = N.useRef(null), j = N.useRef({
    items: o,
    onOpenChange: u
  }), J = w !== "closed", Y = w === "ahead";
  N.useImperativeHandle(y, () => E.current, []), N.useEffect(() => {
    j.current = {
      items: o,
      onOpenChange: u
    };
  });
  const le = (X, ie, Z = !1) => {
    O.current = {
      x: X,
      y: ie,
      keys: Z
    };
    const ge = !Z && _.current?.isConnected ? _.current : document.activeElement;
    se.current !== "open" && (U.current = ge), _.current = null, S((Se) => Se + 1), p("open");
  }, P = w === "open", de = N.useRef(P);
  N.useEffect(() => {
    de.current !== P && (de.current = P, j.current.onOpenChange?.(P));
  }, [P]);
  const me = N.useRef(null), se = N.useRef(w);
  N.useEffect(() => {
    se.current = w, !Y && (me.current?.(!0), me.current = null);
  }), N.useEffect(() => Sr((X) => {
    if (oi() || se.current !== "closed" || rn(E.current)) return X();
    me.current = X, p("ahead");
  }, () => p((X) => X === "ahead" ? "closed" : X), () => `context-menu|${j.current.items.length}|${Hs(E.current)}`, E.current), []), N.useEffect(() => {
    const X = E.current;
    if (c) return;
    let ie = 0, Z = {
      x: 0,
      y: 0
    };
    const ge = () => clearTimeout(ie), Se = (T) => {
      ge(), _.current = document.activeElement, !(T.pointerType !== "touch" || !T.isPrimary || R.current?.contains(T.target)) && (Z = {
        x: T.clientX,
        y: T.clientY
      }, ie = window.setTimeout(() => {
        C.current = performance.now(), le(Z.x, Z.y);
      }, v2));
    }, be = (T) => {
      Math.hypot(T.clientX - Z.x, T.clientY - Z.y) > b2 && ge();
    }, He = (T) => {
      performance.now() - C.current > 1500 || R.current?.contains(T.target) || (C.current = -1 / 0, T.preventDefault(), T.stopPropagation());
    };
    return X.addEventListener("pointerdown", Se), X.addEventListener("pointermove", be), X.addEventListener("pointerup", ge), X.addEventListener("pointercancel", ge), X.addEventListener("click", He, !0), () => {
      ge(), X.removeEventListener("pointerdown", Se), X.removeEventListener("pointermove", be), X.removeEventListener("pointerup", ge), X.removeEventListener("pointercancel", ge), X.removeEventListener("click", He, !0);
    };
  }, [c]);
  const ne = (X) => {
    if (v?.(X), c || X.defaultPrevented || (X.preventDefault(), R.current?.contains(X.target)) || performance.now() - C.current < 1e3) return;
    const ie = X.nativeEvent.pointerType;
    if (X.button !== 2 && !X.ctrlKey && ie !== "mouse" && ie !== "touch" && ie !== "pen") {
      const Z = document.activeElement, ge = (Z && E.current.contains(Z) ? Z : E.current).getBoundingClientRect();
      le(ge.left + Math.min(ge.width / 2, 24), ge.top + Math.min(ge.height / 2, 24), !0);
    } else le(X.clientX, X.clientY);
  };
  return N.useEffect(() => {
    if (!J) return;
    const X = R.current, ie = z.current, Z = L.current, ge = p2(X, V.current), Se = X.offsetWidth, be = X.offsetHeight, He = parseFloat(getComputedStyle(X).borderTopLeftRadius) || 0, T = Math.min(2 * He, Se, be);
    let F = !1, ae = 1, re = 0;
    const he = Ft(0, 600, 46, (_e) => {
      const Ce = F ? us((_e / ae - 0.1) / 0.9) : 1, at = F ? ae : re = us(_e), rt = at === 1, Ht = at ** 1.45, Rl = T + (Se - T) * Ht, Kl = T + (be - T) * Ht, pl = Math.min(1, 0.85 + 0.195 * Ht);
      X.style.transform = Ce === 1 ? "" : `scale(${0.96 + 0.04 * Ce})`, ie.style.width = rt ? "" : `${Rl}px`, ie.style.height = rt ? "" : `${Kl}px`, ie.style.opacity = String(us(at / 0.08) * Ce), Z.style.opacity = String(us((at - 0.3) / 0.4) * Ce), Z.style.transform = rt ? "" : `scale(${pl})`, Z.style.filter = rt || at < 0.3 ? "" : `blur(${6 * (1 - Ht)}px)`;
      const Lt = Math.max(0, Se - Rl / pl), Cl = Math.max(0, be - Kl / pl), [si, Bs] = X.dataset.y === "end" ? [Cl, 0] : [0, Cl], [zr, ci] = X.dataset.x === "end" ? [Lt, 0] : [0, Lt];
      Z.style.clipPath = rt ? "" : `inset(${si}px ${ci}px ${Bs}px ${zr}px round ${He / pl}px)`, F && !Ce && p((on) => on === "leaving" ? "closed" : on);
    });
    if (he.paint(), Y) {
      X.inert = !0;
      const _e = E.current.getBoundingClientRect();
      X.style.left = `${Math.max(0, Math.min(_e.left, innerWidth - Se))}px`, X.style.top = `${Math.max(0, Math.min(_e.top, innerHeight - be))}px`;
      let Ce = 0, at = requestAnimationFrame(function rt() {
        if (Ce === Tm) return p((Ht) => Ht === "ahead" ? "closed" : Ht);
        he.set(++Ce / Tm, !0), at = requestAnimationFrame(rt);
      });
      return () => {
        cancelAnimationFrame(at), he.stop();
      };
    }
    if (typeof X.showPopover == "function") {
      X.setAttribute("popover", "manual");
      try {
        X.showPopover();
      } catch {
        X.removeAttribute("popover");
      }
    }
    const { x: K, y: oe, keys: W } = O.current, ce = K + Se > innerWidth - Sa && K - Se >= Sa, xe = oe + be > innerHeight - Sa && oe - be >= Sa;
    X.dataset.x = ce ? "end" : "start", X.dataset.y = xe ? "end" : "start", X.style.transformOrigin = `${ce ? "100%" : "0"} ${xe ? "100%" : "0"}`, X.style.left = `${Math.max(Sa, Math.min(ce ? K - Se : K, innerWidth - Sa - Se))}px`, X.style.top = `${Math.max(Sa, Math.min(xe ? oe - be : oe, innerHeight - Sa - be))}px`, $.current = {
      ...he,
      set(_e, Ce) {
        _e === 0 && !F && (ae = Math.max(re, 0.05)), F = _e === 0, F ? he.tune(900, 60) : he.tune(600, 46), he.set(_e, Ce);
      }
    }, he.set(1), (W && X.querySelector(".lg-menu-item:not(:disabled)") || X).focus({ preventScroll: !0 });
    const A = performance.now(), I = (_e = !0) => {
      p((Ce) => Ce === "open" ? "leaving" : Ce), _e && U.current instanceof HTMLElement && U.current.focus({ preventScroll: !0 });
    }, ue = (_e) => {
      const Ce = j.current.items[_e];
      !Ce || Ce === "separator" || (I(), Ce.onSelect?.());
    }, ze = m2(X, ge, {
      choose: ue,
      close: () => I()
    }), Te = (_e) => {
      if (_e.button !== 2 || performance.now() - A < 350) return;
      const Ce = _e.target.closest(".lg-menu-item");
      Ce && !Ce.disabled && ue(Number(Ce.dataset.index));
    }, lt = (_e) => {
      _e.target instanceof Node && X.contains(_e.target) || I(!1);
    }, mt = () => I(!1);
    return X.addEventListener("pointerup", Te), document.addEventListener("pointerdown", lt, !0), addEventListener("scroll", lt, !0), addEventListener("resize", mt), addEventListener("blur", mt), () => {
      he.stop(), ze(), $.current = null, X.removeEventListener("pointerup", Te), document.removeEventListener("pointerdown", lt, !0), removeEventListener("scroll", lt, !0), removeEventListener("resize", mt), removeEventListener("blur", mt);
    };
  }, [
    J,
    Y,
    x
  ]), N.useEffect(() => {
    w === "leaving" && $.current?.set(0);
  }, [w]), /* @__PURE__ */ g.jsxs("div", {
    ...h,
    ref: E,
    className: it("lg-context-menu", f),
    onContextMenu: ne,
    children: [m, J && wx.createPortal(/* @__PURE__ */ g.jsxs("div", {
      ref: R,
      role: "menu",
      tabIndex: -1,
      "aria-label": s,
      "aria-hidden": Y || void 0,
      className: "lg-menu-card lg-context-menu-card",
      "data-phase": w,
      "data-lg-extent": "",
      style: Y ? void 0 : {
        left: O.current.x,
        top: O.current.y
      },
      "data-theme": E.current?.closest("[data-theme]")?.getAttribute("data-theme") ?? void 0,
      children: [/* @__PURE__ */ g.jsx(d2, { at: z }), /* @__PURE__ */ g.jsx("div", {
        ref: L,
        role: "none",
        className: "lg-menu-content",
        children: /* @__PURE__ */ g.jsx(f2, {
          items: o,
          plate: V
        })
      })]
    }, x), E.current?.closest("dialog") ?? document.body)]
  });
});
let _m = 0, Mm = () => {
};
function y2() {
  if (!_m++) {
    const r = document.documentElement, o = document.body, { overflow: s, paddingRight: c } = r.style, u = window.innerWidth - r.clientWidth, [f, m] = [window.scrollX, window.scrollY];
    r.style.overflow = "hidden", u > 0 && (r.style.paddingRight = `${parseFloat(getComputedStyle(r).paddingRight) + u}px`);
    const v = window.scrollX !== f || window.scrollY !== m;
    v && (o.scrollLeft = f, o.scrollTop = m), Mm = () => {
      r.style.overflow = s, r.style.paddingRight = c, v && window.scrollTo({
        left: f,
        top: m,
        behavior: "instant"
      });
    };
  }
  return () => {
    --_m || Mm();
  };
}
function sv(r, o, s) {
  const [c, u] = N.useState(!1), f = N.useRef(null), m = N.useRef(o);
  m.current = o, N.useEffect(() => Sr((h) => {
    const y = r.current.parentElement;
    if (oi() || m.current || !y || rn(y)) return h();
    f.current = h, u(!0);
  }, () => {
    f.current = null, u(!1);
  }, () => `${s}|${r.current.className}|${r.current.closest("[data-theme]")?.dataset.theme ?? ""}`, r.current?.parentElement), [r, s]), N.useEffect(() => {
    !o || !f.current || (f.current(), f.current = null, u(!1));
  }, [o]);
  const v = N.useCallback(() => {
    u(!1), f.current?.(!0), f.current = null;
  }, []);
  return [c && !o, v];
}
function x2(r) {
  return r.dataset.ahead = "", r.inert = !0, r.setAttribute("aria-hidden", "true"), () => {
    delete r.dataset.ahead, r.inert = !1, r.removeAttribute("aria-hidden");
  };
}
function As({ dialog: r, latest: o, ahead: s, open: c, className: u, children: f }) {
  const m = N.useRef(null), v = N.useRef(null), h = N.useRef(null);
  return N.useLayoutEffect(() => {
    const y = m.current.closest("dialog");
    !s && !y.open && y.toggleAttribute("data-over", y.ownerDocument.querySelector("dialog.lg-dialog[open]") != null);
  }, []), Al(m), N.useEffect(() => {
    const y = r.current, w = m.current, p = v.current;
    !s && !y.open && y.showModal();
    let x = !1, S = !1;
    const E = Ft(0, 520, 42, ($) => {
      const O = Math.min(1, Math.max(0, $));
      w.style.opacity = String(Math.min(1, O / 0.6)), w.style.transform = $ === 1 ? "" : `scale(${0.92 + 0.08 * $})`, p.style.opacity = String(O), x && $ < 0.02 && !S && (S = !0, y.open && y.close(), o.current.left());
    });
    if (s) {
      const $ = x2(y);
      let O = 0, U = requestAnimationFrame(function C() {
        if (O === 20) return o.current.drawn();
        E.set(++O / 20, !0), U = requestAnimationFrame(C);
      });
      return () => {
        cancelAnimationFrame(U), E.stop(), $();
      };
    }
    const R = y2();
    h.current = ($) => {
      x = !$, x ? E.tune(900, 60) : E.tune(520, 42), E.set($ ? 1 : 0);
    }, E.paint(), h.current(o.current.open);
    const z = ($) => {
      $.preventDefault(), o.current.dismissible && o.current.open && o.current.ask(!1);
    }, L = () => {
      S || y.open || (S = !0, o.current.open && o.current.ask(!1), o.current.left());
    }, V = () => o.current.dismissible && o.current.open && o.current.ask(!1);
    return y.addEventListener("cancel", z), y.addEventListener("close", L), p.addEventListener("click", V), () => {
      h.current = null, S = !0, E.stop(), y.removeEventListener("cancel", z), y.removeEventListener("close", L), p.removeEventListener("click", V), R(), y.open && y.close();
    };
  }, [
    r,
    o,
    s
  ]), N.useEffect(() => h.current?.(c), [c]), /* @__PURE__ */ g.jsxs(g.Fragment, { children: [/* @__PURE__ */ g.jsx("div", {
    ref: v,
    className: "lg-dialog-scrim"
  }), /* @__PURE__ */ g.jsx("div", {
    ref: m,
    className: it("lg-glass lg-dialog-card", u),
    children: f
  })] });
}
const Ss = /* @__PURE__ */ N.forwardRef(function({ open: o, defaultOpen: s = !1, onOpenChange: c, title: u, description: f, actions: m, dismissible: v = !0, children: h, className: y, ...w }, p) {
  const x = N.useRef(null);
  N.useImperativeHandle(p, () => x.current);
  const S = N.useId(), [E, R] = N.useState(s), z = o ?? E, [L, V] = N.useState(z);
  z && !L && V(!0);
  const [$, O] = sv(x, L, "dialog"), U = N.useRef(null);
  return U.current = {
    open: z,
    dismissible: v,
    ask(C) {
      o === void 0 && R(C), c?.(C);
    },
    left: () => V(!1),
    drawn: O
  }, /* @__PURE__ */ g.jsxs("dialog", {
    ref: x,
    role: v ? void 0 : "alertdialog",
    "aria-labelledby": u == null ? void 0 : `${S}-title`,
    "aria-describedby": f == null ? void 0 : `${S}-description`,
    className: it("lg-dialog", y),
    ...w,
    children: [$ && /* @__PURE__ */ g.jsx(As, {
      dialog: x,
      latest: U,
      ahead: !0,
      open: !1,
      children: null
    }, "ahead"), L && /* @__PURE__ */ g.jsxs(As, {
      dialog: x,
      latest: U,
      ahead: !1,
      open: z,
      children: [
        u != null && /* @__PURE__ */ g.jsx("h2", {
          id: `${S}-title`,
          className: "lg-dialog-title",
          children: u
        }),
        f != null && /* @__PURE__ */ g.jsx("p", {
          id: `${S}-description`,
          className: "lg-dialog-description",
          children: f
        }),
        h,
        m != null && /* @__PURE__ */ g.jsx("div", {
          className: "lg-dialog-actions",
          children: m
        })
      ]
    }, "shown")]
  });
}), gf = /* @__PURE__ */ N.forwardRef(function({ variant: o, interactive: s = !1, tint: c, className: u, style: f, ...m }, v) {
  const h = N.useRef(null);
  return N.useImperativeHandle(v, () => h.current), Ls(h, s), Al(h), /* @__PURE__ */ g.jsx("div", {
    ref: h,
    className: it("lg-glass", u),
    "data-variant": o,
    "data-interactive": s ? "" : void 0,
    "data-tint": c ? "" : void 0,
    style: c ? {
      ...f,
      "--lg-tint": c
    } : f,
    ...m
  });
}), zm = 24, w2 = 0.25, S2 = 12, Nm = [
  [0.15, 1],
  [0.34, 0.8],
  [0.6, 0.6],
  [1, 0.4]
], Am = /* @__PURE__ */ new Map();
function E2(r, o = !1) {
  const s = o ? -r : r;
  let c = Am.get(s);
  if (c === void 0) {
    const u = document.createElement("canvas");
    u.width = 1, u.height = 64;
    const f = u.getContext("2d");
    if (!f) return "";
    const m = o ? f.createLinearGradient(0, u.height, 0, 0) : f.createLinearGradient(0, 0, 0, u.height);
    m.addColorStop(Math.max(0, r - 0.4), "#000"), m.addColorStop(r, "transparent"), f.fillStyle = m, f.fillRect(0, 0, 1, u.height), c = u.toDataURL(), Am.set(s, c);
  }
  return c;
}
let T2 = 0;
function _2(r, o = !1) {
  const s = je("filter", {
    id: r,
    x: 0,
    y: 0,
    width: "100%",
    height: "100%",
    "color-interpolation-filters": "sRGB"
  }), c = (m, v) => {
    const h = v ? "foot" : "", y = [], w = [], p = (S, E) => {
      const R = je(S, {
        x: 0,
        y: 0,
        ...E
      });
      return y.push(R), R;
    };
    let x = "SourceGraphic";
    return Nm.forEach(([, S], E) => {
      const R = p("feGaussianBlur", {
        in: "SourceGraphic",
        stdDeviation: 0,
        result: `${h}blurred${E}`
      });
      w.push(R), s.append(p("feImage", {
        href: E2(S, v),
        preserveAspectRatio: "none",
        result: `${h}ramp${E}`
      }), R, p("feComposite", {
        in: `${h}blurred${E}`,
        in2: `${h}ramp${E}`,
        operator: "in",
        result: `${h}more${E}`
      }), p("feComposite", {
        in: x,
        in2: `${h}ramp${E}`,
        operator: "out",
        result: `${h}less${E}`
      }), p("feComposite", {
        in: `${h}more${E}`,
        in2: `${h}less${E}`,
        operator: "arithmetic",
        k1: 0,
        k2: 1,
        k3: 1,
        k4: 0,
        result: `${h}soft${E}`
      })), x = `${h}soft${E}`;
    }), s.append(p("feFlood", {
      "flood-color": "#000",
      result: `${h}band`
    }), je("feComposite", {
      in: m,
      in2: `${h}band`,
      operator: "out",
      result: `${h}sharp`
    }), je("feComposite", {
      in: x,
      in2: `${h}sharp`,
      operator: "arithmetic",
      k1: 0,
      k2: 1,
      k3: 1,
      k4: 0,
      result: `${h}done`
    })), (S, E, R) => {
      for (const L of y)
        L.setAttribute("y", String(R)), L.setAttribute("width", String(E)), L.setAttribute("height", String(S));
      const z = Math.min(S2, S * w2);
      w.forEach((L, V) => L.setAttribute("stdDeviation", String(Math.round(z * Nm[V][0] * 100) / 100)));
    };
  }, u = c("SourceGraphic", !1), f = o ? c("done", !0) : void 0;
  return {
    filter: s,
    fit(m, v, h = 0, y = 0) {
      u(m, v, 0), f?.(h, v, Math.max(0, y - h));
    }
  };
}
function cv({ view: r, bar: o = !1, foot: s = !1 }) {
  return N.useEffect(() => {
    const c = r.current, u = c?.parentElement, f = u?.querySelector(":scope > .lg-scroll-edge"), m = s ? u?.querySelector(":scope > .lg-scroll-edge[data-foot]") : null, v = u?.querySelector(":scope > .lg-scroller"), h = v?.firstElementChild;
    if (!c || !u || !f || !v || !h) return;
    const y = Ds() ? void 0 : _2(`lg-scroll-${++T2}`, s);
    y && wr().append(y.filter);
    let w = "", p = "", x = "", S = 0, E = 1;
    const R = () => {
      const _ = c.scrollTop / E;
      Math.abs(v.scrollTop - _) >= 1 && (v.scrollTop = _);
    }, z = () => {
      const _ = v.scrollTop * E;
      Math.abs(c.scrollTop - _) > E + 0.5 && (c.scrollTop = _);
    }, L = () => {
      const _ = c.scrollTop, j = String(y ? _ >= 1 : Math.round(Math.min(1, Math.max(0, _ / zm)) * 100) / 100);
      if (j !== p && (p = j, y || u.style.setProperty("--lg-edge-top", j), _ >= 1 || !y && _ > 0 ? u.dataset.under = "" : delete u.dataset.under), m && !y) {
        const J = S - _, Y = String(Math.round(Math.min(1, Math.max(0, J / zm)) * 100) / 100);
        Y !== x && (x = Y, u.style.setProperty("--lg-edge-bottom", Y), J > 0 ? u.dataset.over = "" : delete u.dataset.over);
      }
      R();
    }, V = () => {
      const _ = c.scrollHeight > c.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(c).overflowY), j = _ && parseFloat(getComputedStyle(f).height) || 0, J = _ && m && parseFloat(getComputedStyle(m).height) || 0, Y = u.clientWidth, le = _ ? `${j} ${J} ${Y} ${c.scrollHeight} ${c.clientHeight}` : "";
      if (le !== w) {
        if (w = le, _) {
          const P = y ? "filter" : "backdrop";
          u.dataset.soften !== P && (u.dataset.soften = P);
          const de = `${v.offsetWidth - v.clientWidth}px`;
          u.style.getPropertyValue("--lg-scroll-gutter") !== de && u.style.setProperty("--lg-scroll-gutter", de);
          const me = `${v.clientHeight * c.scrollHeight / c.clientHeight}px`;
          h.style.height !== me && (h.style.height = me), E = (c.scrollHeight - c.clientHeight) / (v.scrollHeight - v.clientHeight || 1) || 1, S = c.scrollHeight - c.clientHeight, x = "", L();
        } else delete u.dataset.soften;
        y && (j > 0 ? (y.fit(j, Y, J, u.clientHeight), u.style.filter = `url(#${y.filter.id})`) : u.style.removeProperty("filter"));
      }
    };
    V(), L(), c.addEventListener("scroll", L, { passive: !0 }), v.addEventListener("scroll", z, { passive: !0 });
    const $ = typeof ResizeObserver > "u" ? void 0 : new ResizeObserver(V), O = () => {
      if ($) {
        $.disconnect(), $.observe(c);
        for (const _ of c.children) $.observe(_);
      }
    };
    O();
    const U = $ && typeof MutationObserver < "u" ? new MutationObserver(O) : void 0;
    U?.observe(c, { childList: !0 });
    const C = typeof MutationObserver < "u" ? new MutationObserver(V) : void 0;
    return u.parentElement && C?.observe(u.parentElement, {
      attributes: !0,
      attributeFilter: ["data-top"]
    }), () => {
      c.removeEventListener("scroll", L), v.removeEventListener("scroll", z), $?.disconnect(), U?.disconnect(), C?.disconnect(), y?.filter.remove(), u.style.removeProperty("--lg-edge-top"), u.style.removeProperty("--lg-edge-bottom"), u.style.removeProperty("--lg-scroll-gutter"), u.style.removeProperty("filter"), delete u.dataset.soften, delete u.dataset.under, delete u.dataset.over;
    };
  }, [
    r,
    o,
    s
  ]), /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
    /* @__PURE__ */ g.jsxs("div", {
      className: "lg-scroll-edge",
      "data-bar": o ? "" : void 0,
      "aria-hidden": "true",
      children: [
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {})
      ]
    }),
    s ? /* @__PURE__ */ g.jsxs("div", {
      className: "lg-scroll-edge",
      "data-foot": "",
      "aria-hidden": "true",
      children: [
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {}),
        /* @__PURE__ */ g.jsx("i", {})
      ]
    }) : null,
    /* @__PURE__ */ g.jsx("div", {
      className: "lg-scroller",
      "aria-hidden": "true",
      tabIndex: -1,
      children: /* @__PURE__ */ g.jsx("i", {})
    })
  ] });
}
const uv = /* @__PURE__ */ N.createContext(null);
function hf(r) {
  const o = N.useContext(uv);
  if (!o) throw new Error(`${r} must be inside a Modal`);
  return o;
}
const cr = /* @__PURE__ */ N.forwardRef(function({ className: o, ...s }, c) {
  return /* @__PURE__ */ g.jsx("div", {
    ref: c,
    className: it("lg-sheet-bar lg-modal-bar", o),
    ...s
  });
}), jd = /* @__PURE__ */ N.forwardRef(function({ className: o, ...s }, c) {
  const u = hf("ModalTitle");
  return /* @__PURE__ */ g.jsx("h2", {
    ref: c,
    id: u.title,
    className: it("lg-sheet-title", o),
    ...s
  });
}), Rm = /* @__PURE__ */ N.forwardRef(function({ className: o, ...s }, c) {
  return /* @__PURE__ */ g.jsx("div", {
    ref: c,
    className: it("lg-sheet-action", o),
    ...s
  });
}), Cm = /* @__PURE__ */ N.forwardRef(function({ className: o, children: s, icon: c, onClick: u, ...f }, m) {
  const v = hf("ModalClose"), h = s == null && c == null;
  return /* @__PURE__ */ g.jsx(Me, {
    ref: m,
    className: it(h && "lg-sheet-close", o),
    "aria-label": h ? "Close" : void 0,
    icon: h ? /* @__PURE__ */ g.jsx("svg", {
      viewBox: "0 0 16 16",
      width: "16",
      height: "16",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: "1.75",
      strokeLinecap: "round",
      "aria-hidden": "true",
      children: /* @__PURE__ */ g.jsx("path", { d: "M3.5 3.5l9 9M12.5 3.5l-9 9" })
    }) : c,
    onClick: (y) => {
      u?.(y), y.defaultPrevented || v.close();
    },
    ...f,
    children: s
  });
}), Od = /* @__PURE__ */ N.forwardRef(function({ className: o, ...s }, c) {
  const u = hf("ModalBody");
  return N.useImperativeHandle(c, () => u.body.current), /* @__PURE__ */ g.jsxs("div", {
    className: "lg-scroll lg-modal-scroll",
    children: [/* @__PURE__ */ g.jsx("div", {
      ref: u.body,
      className: it("lg-modal-body", o),
      ...s
    }), /* @__PURE__ */ g.jsx(cv, {
      view: u.body,
      bar: u.bar
    })]
  });
}), ds = /* @__PURE__ */ N.forwardRef(function({ className: o, ...s }, c) {
  return /* @__PURE__ */ g.jsx("div", {
    ref: c,
    className: it("lg-modal-footer", o),
    ...s
  });
}), Pa = (r, o) => N.isValidElement(r) && r.type === o, ri = /* @__PURE__ */ Object.assign(N.forwardRef(function({ open: o, defaultOpen: s = !1, onOpenChange: c, title: u, closeButton: f = !0, action: m, footer: v, dismissible: h = !0, size: y, children: w, className: p, ...x }, S) {
  const E = N.useRef(null), R = N.useRef(null);
  N.useImperativeHandle(S, () => E.current);
  const z = N.useId(), [L, V] = N.useState(s), $ = o ?? L, [O, U] = N.useState($);
  $ && !O && U(!0);
  const [C, _] = sv(E, O, "modal"), j = N.useRef(null);
  j.current = {
    open: $,
    dismissible: h,
    ask(se) {
      o === void 0 && V(se), c?.(se);
    },
    left: () => U(!1),
    drawn: _
  };
  const J = N.Children.toArray(w), Y = J.find((se) => Pa(se, cr)) ?? (u != null || f || m != null ? /* @__PURE__ */ g.jsxs(cr, { children: [
    u != null && /* @__PURE__ */ g.jsx(jd, { children: u }),
    f && /* @__PURE__ */ g.jsx(Cm, { "data-side": m != null ? "near" : "far" }),
    m != null && /* @__PURE__ */ g.jsx(Rm, { children: m })
  ] }) : null), le = J.find((se) => Pa(se, ds)) ?? (v != null ? /* @__PURE__ */ g.jsx(ds, { children: v }) : null), P = J.find((se) => Pa(se, Od)) ?? /* @__PURE__ */ g.jsx(Od, { children: J.filter((se) => !Pa(se, cr) && !Pa(se, ds)) }), de = Pa(Y, cr) && N.Children.toArray(Y.props.children).some((se) => Pa(se, jd)), me = {
    title: `${z}-title`,
    body: R,
    bar: Y != null,
    close: () => j.current.open && j.current.ask(!1)
  };
  return /* @__PURE__ */ g.jsxs("dialog", {
    ref: E,
    "aria-labelledby": !de || x["aria-label"] != null ? void 0 : me.title,
    className: it("lg-dialog lg-modal", p),
    "data-size": y,
    ...x,
    children: [C && /* @__PURE__ */ g.jsx(As, {
      dialog: E,
      latest: j,
      ahead: !0,
      open: !1,
      className: "lg-modal-card",
      children: /* @__PURE__ */ g.jsx("span", {
        className: "lg-ahead-thumb",
        "aria-hidden": "true"
      })
    }, "ahead"), O && /* @__PURE__ */ g.jsx(As, {
      dialog: E,
      latest: j,
      ahead: !1,
      open: $,
      className: "lg-modal-card",
      children: /* @__PURE__ */ g.jsxs(uv.Provider, {
        value: me,
        children: [
          P,
          le,
          Y
        ]
      })
    }, "shown")]
  });
}), {
  Header: cr,
  Title: jd,
  Action: Rm,
  Close: Cm,
  Body: Od,
  Footer: ds
});
N.forwardRef(function({ bar: o, foot: s, className: c, style: u, children: f, ...m }, v) {
  const h = N.useRef(null);
  N.useImperativeHandle(v, () => h.current, []);
  const y = (p) => typeof p == "number" ? `${p}px` : p, w = {
    ...o == null ? void 0 : { "--lg-edge-top-size": y(o) },
    ...s == null ? void 0 : { "--lg-edge-bottom-size": y(s) }
  };
  return /* @__PURE__ */ g.jsxs("div", {
    className: it("lg-scroll lg-scroll-area", c),
    "data-bar": o == null ? void 0 : "",
    "data-foot": s == null ? void 0 : "",
    style: {
      ...w,
      ...u
    },
    children: [/* @__PURE__ */ g.jsx("div", {
      ...m,
      ref: h,
      className: "lg-scroll-view",
      children: f
    }), /* @__PURE__ */ g.jsx(cv, {
      view: h,
      bar: o != null,
      foot: s != null
    })]
  });
});
const Pd = (r, o) => o || performance.now() - r >= 150, en = (r, o, s) => Math.min(s, Math.max(o, r)), M2 = [
  "ArrowLeft",
  "ArrowRight",
  "Home",
  "End"
], ur = [
  1024,
  58.9,
  676,
  47.8
], Dd = 0.5, z2 = [
  2500,
  94,
  576,
  44.2
], N2 = {
  strength: 0.2,
  strengthProperty: "--lg-tab-bend",
  dispersion: 4,
  dispersionProperty: "--lg-tab-dispersion",
  depth: 4,
  dome: 0,
  splay: 1,
  ink: !0,
  blur: 3,
  lightLifts: !0
}, A2 = {
  strength: 0.3,
  strengthProperty: "--lg-segment-bend",
  dispersion: 0.1,
  depth: 2.5,
  dome: 0,
  splay: 1,
  lightLifts: !0
};
function dv({ bar: r, glass: o, thumb: s, labels: c, lensed: u, lens: f, tint: m, row: v }, h, y, w, p = !0) {
  const x = [...c.querySelectorAll(".lg-tab")];
  let S = 0, E = 0, R = 0, z = 0, L = 0, V = 16, $ = 12, O = -1, U = !1, C = 0, _ = null;
  const j = {
    x: 0,
    lift: 0
  }, J = Us(f, u, h, c), Y = y && ai() ? Fx(f, h) : null;
  let le = !1;
  const P = () => r.toggleAttribute("data-away", O < 0 || Math.abs(j.x - O * S) > 0.5), de = () => {
    const A = getComputedStyle(r);
    L = parseFloat(A.paddingLeft) || 0, S = (r.clientWidth - L - (parseFloat(A.paddingRight) || 0)) / x.length, z = parseFloat(A.getPropertyValue("--lg-thumb-inset")) || 0, E = S - 2 * z, R = f.offsetHeight, V = parseFloat(A.getPropertyValue("--lg-lens-grow-x")) || 0, $ = parseFloat(A.getPropertyValue("--lg-lens-grow-y")) || 0;
  }, me = () => {
    const { x: A, lift: I } = j, ue = 1 + V / E * I, ze = 1 + $ / R * I, Te = `translateX(${A}px) scale(${ue}, ${ze})`;
    f.style.transform = m.style.transform = Te, s && (s.style.transform = Te), f.style.setProperty("--lg-lift", String(en(I, 0, 1))), f.style.setProperty("--lg-lift-y", String(ze)), v.style.transform = `scale(${1 / ue}, ${1 / ze}) translate(${-A + (ue - 1) * (z + E / 2)}px, ${(ze - 1) * (z + R / 2)}px)`, !_ && I < 0.01 && delete r.dataset.refracting, P(), I > 0.01 !== le && (le = I > 0.01, r.toggleAttribute("data-lensing", le), J.setActive(le));
    const lt = en(I, 0, 1), mt = en((I - Dd) / 0.5, 0, 1);
    f.style.setProperty("--lg-rest", String(en(1 - I / Dd, 0, 1))), f.style.setProperty("--lg-under", String(mt)), r.toggleAttribute("data-under", I > Dd), J.update(lt), Y?.update(mt);
  }, se = Ft(0, ur[0], ur[1], (A) => {
    j.x = A, me();
  }), ne = Ft(0, ur[2], ur[3], (A) => {
    j.lift = A, me();
  }), X = (A, I, ue = !1) => {
    const [ze, Te, lt, mt] = _ ? z2 : ur;
    se.tune(ze, Te), ne.tune(lt, mt), se.set(A, ue), ne.set(I ? 1 : 0, ue);
  }, ie = (A = !1) => {
    if (P(), _) return;
    const I = O >= 0;
    I ? delete r.dataset.hidden : r.dataset.hidden = "", I && X(O * S, !1, A || !U), U = I;
  }, Z = (A) => en(_.anchor + (A.clientX - _.x) / _.scale, 0, S * (x.length - 1)), ge = (A, I, ue) => {
    const ze = (A.clientX - I.left) / ue;
    o.style.setProperty("--lg-x", `${en(ze / (I.width / ue) * 100, 0, 100)}%`), f.style.setProperty("--lg-x", `${en((ze - L - z - j.x) / E * 100, 0, 100)}%`);
  }, Se = () => {
    const A = _;
    return _ = null, delete r.dataset.lifted, delete f.dataset.pressed, A && r.hasPointerCapture(A.id) && r.releasePointerCapture(A.id), A;
  };
  let be = !1;
  const He = () => {
    de(), r.toggleAttribute("data-light", parseFloat(getComputedStyle(f).getPropertyValue("--lg-lens-shine")) < 0), Y?.refit();
  }, T = (A) => {
    const I = A.target.closest(".lg-tab");
    if (!A.isPrimary || A.button !== 0 || _ || !I || A.metaKey || A.ctrlKey || A.shiftKey || A.altKey) return;
    cancelAnimationFrame(C), C = 0, He();
    const ue = r.getBoundingClientRect();
    _ = {
      id: A.pointerId,
      x: A.clientX,
      anchor: x.indexOf(I) * S,
      moved: !1,
      box: ue,
      scale: r.offsetWidth && ue.width ? ue.width / r.offsetWidth : 1,
      at: performance.now()
    }, be = !1, r.dataset.lifted = "", r.dataset.refracting = "", delete r.dataset.hidden, f.dataset.pressed = "", ge(A, ue, _.scale), X(_.anchor, !0, !U), U = !0;
  }, F = (A) => {
    A.pointerId === _?.id && (!_.moved && Math.abs(A.clientX - _.x) > 6 && (_.moved = !0, r.setPointerCapture(A.pointerId)), _.moved && X(Z(A), !0), ge(A, _.box, _.scale));
  }, ae = (A) => {
    if (A.pointerId !== _?.id || A.type === "lostpointercapture" && A.target !== r) return;
    const I = Math.round(Z(A) / S), { moved: ue, box: ze } = Se(), Te = A.clientY >= ze.top - 24 && A.clientY <= ze.bottom + 24;
    A.type === "pointerup" && (ue || Te) ? (be = !0, C = requestAnimationFrame(() => {
      C = 0, ie();
    }), x[I]?.click()) : (be = ue, ie());
  }, re = (A) => {
    _ && A.cancelable && Pd(_.at, _.moved) && A.preventDefault();
  }, he = (A) => {
    if (A.isTrusted && be && A.detail !== 0) {
      be = !1, A.preventDefault();
      return;
    }
    const I = A.target.closest(".lg-tab");
    if (!I || A.metaKey || A.ctrlKey || A.shiftKey || A.altKey) return;
    const ue = x.indexOf(I);
    I instanceof HTMLAnchorElement && (O = ue, ie()), w(ue);
  }, K = (A) => {
    const I = A.target.closest(".lg-tab");
    if (!I || I instanceof HTMLAnchorElement || !M2.includes(A.key)) return;
    A.preventDefault();
    const ue = x.indexOf(I), ze = A.key === "Home" ? 0 : A.key === "End" ? x.length - 1 : (ue + (A.key === "ArrowRight" ? 1 : x.length - 1)) % x.length;
    w(ze), x[ze]?.focus();
  }, oe = () => {
    cancelAnimationFrame(C), C = 0, Se(), ie(!0);
  }, W = () => {
    document.hidden && oe();
  }, ce = new ResizeObserver(() => {
    de(), _ || ie(!0);
  });
  de(), r.dataset.ready = "", r.addEventListener("pointerdown", T), window.addEventListener("pointermove", F), window.addEventListener("pointerup", ae), window.addEventListener("pointercancel", ae), r.addEventListener("lostpointercapture", ae), r.addEventListener("touchmove", re, { passive: !1 }), r.addEventListener("click", he, !0), r.addEventListener("keydown", K), document.addEventListener("visibilitychange", W), window.addEventListener("blur", oe), ce.observe(r);
  const xe = p ? R2(r, h, y, () => _ ? -1 : O) : () => {
  };
  return {
    setActive(A) {
      cancelAnimationFrame(C), C = 0, O = A, ie();
    },
    hold(A) {
      He(), r.dataset.lifted = r.dataset.refracting = f.dataset.pressed = "", se.set((O + (O ? -A : A) / 2) * S, !0), ne.set(A, !0);
    },
    destroy() {
      xe(), cancelAnimationFrame(C), se.stop(), ne.stop(), J.destroy(), Y?.destroy(), ce.disconnect();
      for (const A of [
        "ready",
        "hidden",
        "lifted",
        "refracting",
        "lensing",
        "away",
        "light",
        "under"
      ]) delete r.dataset[A];
      r.removeEventListener("pointerdown", T), window.removeEventListener("pointermove", F), window.removeEventListener("pointerup", ae), window.removeEventListener("pointercancel", ae), r.removeEventListener("lostpointercapture", ae), r.removeEventListener("touchmove", re), r.removeEventListener("click", he, !0), r.removeEventListener("keydown", K), document.removeEventListener("visibilitychange", W), window.removeEventListener("blur", oe);
    }
  };
}
const jm = 20;
function R2(r, o, s, c) {
  let u = null, f = null, m = () => {
  }, v = 0;
  const h = () => {
    cancelAnimationFrame(v), m(), f?.destroy(), u?.remove(), f = u = null;
  };
  return Sr((w) => {
    const p = c();
    if (oi() || p < 0 || rn(r)) return w();
    u = cf(r);
    const x = (E) => u.querySelector(E);
    m = ov(x(".lg-tab-lens"), s === !1), f = dv({
      bar: u,
      glass: x(".lg-tab-bar-glass"),
      thumb: x(".lg-segmented-thumb"),
      labels: x(".lg-tab-labels"),
      lensed: x(".lg-tab-lensed"),
      lens: x(".lg-tab-lens"),
      tint: x(".lg-tab-tint"),
      row: x(".lg-tab-row")
    }, o, s, () => {
    }, !1), f.setActive(p);
    let S = 0;
    v = requestAnimationFrame(function E() {
      if (S === jm)
        return h(), w(!0);
      f.hold(++S / jm), v = requestAnimationFrame(E);
    });
  }, h, () => Hs(r, r.querySelector(".lg-tab-lens") ?? r), r);
}
function fs(r) {
  return r.icon === void 0 ? /* @__PURE__ */ g.jsx("span", {
    className: "lg-tab-text",
    children: r.label
  }) : /* @__PURE__ */ g.jsxs(g.Fragment, { children: [/* @__PURE__ */ g.jsx("span", {
    className: "lg-tab-icon",
    "aria-hidden": !0,
    children: r.icon
  }), /* @__PURE__ */ g.jsx("span", {
    className: "lg-tab-label",
    children: r.label
  })] });
}
const C2 = /* @__PURE__ */ N.forwardRef(function({ kind: o, items: s, value: c, defaultValue: u = null, onValueChange: f, link: m = "a", className: v, style: h, ...y }, w) {
  const p = o === "segmented", x = N.useRef(null);
  N.useImperativeHandle(w, () => x.current);
  const S = N.useRef(null), E = N.useRef(null), R = N.useRef(null), z = N.useRef(null), L = N.useRef(null), V = N.useRef(null), $ = N.useRef(null), O = N.useRef(null), [U, C] = Er(c, u, f), _ = s.findIndex((P) => P.value === U), j = N.useRef({
    items: s,
    selected: _,
    setValue: C
  }), J = s.map((P) => P.value).join(`
`), Y = !p && s.every((P) => P.href !== void 0), le = !p && s.some((P) => P.icon !== void 0);
  return Al(S), Al(L, !0, p), N.useEffect(() => {
    j.current = {
      items: s,
      selected: _,
      setValue: C
    };
  }), N.useEffect(() => {
    const P = dv({
      bar: x.current,
      glass: S.current,
      thumb: E.current,
      labels: R.current,
      lensed: z.current,
      lens: L.current,
      tint: V.current,
      row: $.current
    }, p ? A2 : N2, !p, (de) => {
      const me = j.current.items[de];
      me && j.current.setValue(me.value);
    });
    return P.setActive(j.current.selected), O.current = P, () => {
      P.destroy(), O.current = null;
    };
  }, [J, p]), yr(() => {
    O.current?.setActive(_);
  }, [_]), /* @__PURE__ */ g.jsxs("div", {
    ref: x,
    role: p ? "radiogroup" : Y ? "navigation" : "tablist",
    "data-icons": le ? "" : void 0,
    className: it(p ? "lg-segmented" : "lg-tab-bar", v),
    style: {
      ...h,
      "--lg-index": Math.max(_, 0),
      "--lg-tabs": s.length
    },
    ...y,
    children: [
      /* @__PURE__ */ g.jsx("span", {
        ref: S,
        className: "lg-glass lg-tab-bar-glass",
        "aria-hidden": !0
      }),
      p && /* @__PURE__ */ g.jsx("span", {
        ref: E,
        className: "lg-segmented-thumb",
        "aria-hidden": !0
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: R,
        className: "lg-tab-labels",
        role: "none",
        children: s.map((P, de) => P.href !== void 0 ? /* @__PURE__ */ g.jsx(m, {
          href: P.href,
          className: "lg-tab",
          "data-selected": de === _ ? "" : void 0,
          "aria-current": de === _ ? "page" : void 0,
          draggable: !1,
          children: /* @__PURE__ */ g.jsx("span", {
            className: "lg-tab-face",
            children: fs(P)
          })
        }, P.value) : /* @__PURE__ */ g.jsx("button", {
          type: "button",
          role: p ? "radio" : "tab",
          className: "lg-tab",
          "data-selected": de === _ ? "" : void 0,
          "aria-selected": p ? void 0 : de === _,
          "aria-checked": p ? de === _ : void 0,
          tabIndex: de === _ || _ < 0 && de === 0 ? 0 : -1,
          children: /* @__PURE__ */ g.jsx("span", {
            className: "lg-tab-face",
            children: fs(P)
          })
        }, P.value))
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: z,
        className: "lg-tab-labels lg-tab-lensed",
        "aria-hidden": !0,
        children: s.map((P, de) => /* @__PURE__ */ g.jsx("span", {
          className: "lg-tab-copy",
          "data-selected": de === _ ? "" : void 0,
          children: fs(P)
        }, P.value))
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: V,
        className: "lg-tab-tint",
        "aria-hidden": !0,
        children: /* @__PURE__ */ g.jsx("span", {
          ref: $,
          className: "lg-tab-row",
          children: s.map((P) => /* @__PURE__ */ g.jsx("span", {
            className: "lg-tab-copy",
            children: fs(P)
          }, P.value))
        })
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: L,
        className: "lg-glass lg-tab-lens",
        "aria-hidden": !0,
        children: /* @__PURE__ */ g.jsx("span", { className: "lg-tab-rim" })
      })
    ]
  });
}), j2 = /* @__PURE__ */ N.forwardRef(function({ size: o, ...s }, c) {
  return /* @__PURE__ */ g.jsx(C2, {
    ref: c,
    kind: "segmented",
    "data-size": o,
    ...s
  });
}), Na = /* @__PURE__ */ N.forwardRef(function({ items: o, value: s, defaultValue: c, onValueChange: u, size: f, className: m, style: v, ...h }, y) {
  const w = N.useRef(null), p = N.useRef(null);
  N.useImperativeHandle(y, () => p.current), Al(w);
  const x = c ?? o[0]?.value ?? "", [S, E] = Er(s, x, u), R = N.useRef({
    value: S,
    initial: x,
    setValue: E
  });
  return R.current = {
    value: S,
    initial: x,
    setValue: E
  }, N.useEffect(() => {
    const z = p.current, L = z.form;
    if (!L) return;
    const V = () => setTimeout(() => {
      const { value: $, initial: O, setValue: U } = R.current;
      $ !== O && U(O), z.value = O;
    });
    return L.addEventListener("reset", V), () => L.removeEventListener("reset", V);
  }, []), /* @__PURE__ */ g.jsxs("span", {
    ref: w,
    className: it("lg-glass lg-select", m),
    style: v,
    "data-disabled": h.disabled ? "" : void 0,
    "data-size": f,
    children: [/* @__PURE__ */ g.jsx("select", {
      ref: p,
      value: S,
      onChange: (z) => E(z.target.value),
      ...h,
      children: o.map((z) => /* @__PURE__ */ g.jsx("option", {
        value: z.value,
        disabled: z.disabled,
        children: z.label
      }, z.value))
    }), /* @__PURE__ */ g.jsx("svg", {
      viewBox: "0 0 16 16",
      "aria-hidden": "true",
      children: /* @__PURE__ */ g.jsx("path", { d: "m5 6.5 3-3 3 3M5 9.5l3 3 3-3" })
    })]
  });
});
N.createContext(null);
N.createContext({
  collapsible: "none",
  icons: !1,
  value: null,
  select: () => {
  }
});
N.createContext(null);
N.createContext(null);
const Om = /* @__PURE__ */ N.forwardRef(function({ value: o, defaultValue: s = 0, onValueChange: c, min: u = -1 / 0, max: f = 1 / 0, step: m = 1, name: v, disabled: h, size: y, className: w, ...p }, x) {
  const S = N.useRef(null);
  N.useImperativeHandle(x, () => S.current), Ls(S), Al(S);
  const [E, R] = Er(o, s, c), z = N.useRef({
    value: E,
    defaultValue: s,
    setValue: R
  });
  z.current = {
    value: E,
    defaultValue: s,
    setValue: R
  }, N.useEffect(() => {
    const j = S.current.closest("form");
    if (!j || v == null) return;
    const J = () => {
      const { value: Y, defaultValue: le, setValue: P } = z.current;
      Y !== le && P(le);
    };
    return j.addEventListener("reset", J), () => j.removeEventListener("reset", J);
  }, [v]);
  const L = (String(m).split(".")[1] ?? "").length, V = (j) => {
    const J = Math.min(f, Math.max(u, Number((E + j * m).toFixed(L))));
    J !== E && R(J);
  }, $ = N.useRef(V);
  $.current = V;
  const O = N.useRef(0), U = () => {
    clearTimeout(O.current), clearInterval(O.current);
  };
  N.useEffect(() => U, []);
  const C = (j) => (J) => {
    J.button === 0 && (U(), O.current = window.setTimeout(() => {
      O.current = window.setInterval(() => $.current(j), 100);
    }, 450));
  }, _ = (j, J, Y) => {
    const le = j < 0 ? E <= u : E >= f;
    return /* @__PURE__ */ g.jsx("button", {
      type: "button",
      "aria-label": J,
      "aria-disabled": le || void 0,
      disabled: h,
      onClick: (P) => P.detail === 0 && V(j),
      onPointerDown: (P) => {
        P.button !== 0 || le || (V(j), C(j)(P));
      },
      onPointerUp: U,
      onPointerLeave: U,
      onPointerCancel: U,
      children: /* @__PURE__ */ g.jsx("svg", {
        viewBox: "0 0 16 16",
        "aria-hidden": "true",
        children: /* @__PURE__ */ g.jsx("path", { d: Y })
      })
    });
  };
  return /* @__PURE__ */ g.jsxs("div", {
    ref: S,
    role: "group",
    className: it("lg-glass lg-stepper", w),
    "data-disabled": h ? "" : void 0,
    "data-size": y,
    ...p,
    children: [
      _(-1, "Decrease", "M3.5 8h9"),
      _(1, "Increase", "M3.5 8h9M8 3.5v9"),
      /* @__PURE__ */ g.jsx("output", {
        className: "lg-stepper-value",
        "aria-live": "polite",
        children: E
      }),
      v != null && /* @__PURE__ */ g.jsx("input", {
        type: "hidden",
        name: v,
        value: E,
        disabled: h
      })
    ]
  });
}), O2 = 57.9 * (26 / 67), gs = (r) => Math.min(1, Math.max(0, r)), ef = {
  strength: 0.45,
  strengthProperty: "--lg-switch-bend",
  dispersion: 1,
  depth: 2,
  dome: 6,
  splay: 0.4
}, D2 = {
  depth: 0.35,
  bend: 0.6,
  dispersion: 0.5,
  blur: 1,
  zoom: 0.8,
  saturate: 1.45,
  rim: 0.9
}, Dm = 20;
function U2(r, o, s) {
  let c = null, u = null, f = 0;
  const m = () => {
    cancelAnimationFrame(f), u?.destroy(), c?.remove(), u = c = null;
  };
  return Sr((h) => {
    if (oi() || s() || rn(r)) return h();
    c = cf(r);
    const y = (S) => c.querySelector(S), w = y(".lg-switch-thumb"), p = y(".lg-thumb-face");
    u = Us(w, y(".lg-switch-inset"), ef, y(".lg-switch-bed"));
    let x = 0;
    f = requestAnimationFrame(function S() {
      if (x === Dm)
        return m(), h(!0);
      const E = ++x / Dm;
      w.style.transform = `translate(${E * o()}px, -50%) scale(${0.65 + 0.25 * E})`, p.style.opacity = String(1 - 0.85 * E), c.style.setProperty("--lg-lift", String(E)), u.setActive(!0), u.update(), f = requestAnimationFrame(S);
    });
  }, m, () => Hs(r, r.querySelector(".lg-switch-thumb")), r);
}
const ni = /* @__PURE__ */ N.forwardRef(function({ checked: o, defaultChecked: s = !1, onCheckedChange: c, className: u, ...f }, m) {
  const v = N.useRef(null), h = N.useRef(null), y = N.useRef(null), w = N.useRef(null), p = N.useRef(null), x = N.useRef(null), S = N.useRef(null), E = N.useRef(null), [R, z] = Er(o, s, c), L = O2, V = N.useRef({
    checked: R,
    setChecked: z,
    travel: L
  }), $ = N.useRef(null), O = N.useRef(null);
  return N.useImperativeHandle(m, () => v.current), N.useEffect(() => {
    V.current = {
      checked: R,
      setChecked: z,
      travel: L
    }, $.current?.position.set(R ? 1 : 0), $.current?.color.set(R ? 1 : 0);
  }, [
    R,
    z,
    L
  ]), N.useEffect(() => {
    $.current?.position.paint();
  }, [L]), N.useEffect(() => {
    const U = v.current, C = [p.current, x.current], _ = S.current, j = E.current, J = () => Us(_, w.current, ef, h.current), Y = Ds() && u1(), le = Y ? Qm(_, null, ef, {
      layers: () => [y.current, p.current],
      replaces: h.current,
      tune: D2,
      instead: J
    }) : J();
    let P = 0, de = 0.65;
    const me = () => {
      _.style.transform = `translate(${P}px, -50%) scale(${de})`, le.update();
    }, se = V.current.checked ? 1 : 0, ne = Ft(se, 1e3, 80, (W) => {
      P = W * V.current.travel, me();
    }), X = Ft(se, 1e3, 80, (W) => {
      for (const ce of C) ce.style.opacity = String(gs(W));
    }), ie = Ft(0, 2e3, 80, (W) => {
      de = 0.65 + 0.25 * W, j.style.opacity = String(1 - 0.85 * gs(W)), U.style.setProperty("--lg-lift", String(gs(W))), le.setActive(W > 0.01), me();
    });
    $.current = {
      position: ne,
      color: X
    }, ne.paint(), X.paint(), ie.paint();
    let Z = null, ge = !1;
    const Se = () => !!Z || U.disabled, be = Y ? Jx((W) => ie.set(W, !0), Se) : O.current = U2(U, () => V.current.travel, Se), He = () => {
      ne.set(V.current.checked ? 1 : 0), X.set(V.current.checked ? 1 : 0);
    }, T = (W) => {
      const ce = Z;
      if (Z = null, ie.set(0), ce && U.hasPointerCapture(ce.id) && U.releasePointerCapture(ce.id), W === void 0 || W === V.current.checked) return He();
      V.current.setChecked(W), requestAnimationFrame(He);
    }, F = (W) => {
      if (!W.isPrimary || W.button !== 0 || U.disabled) return;
      W.preventDefault(), ge = !1;
      const ce = U.getBoundingClientRect();
      Z = {
        id: W.pointerId,
        x: W.clientX,
        y: W.clientY,
        from: V.current.checked ? 1 : 0,
        moved: !1,
        at: performance.now(),
        box: ce,
        scale: U.offsetWidth && ce.width ? ce.width / U.offsetWidth : 1
      }, U.setPointerCapture(W.pointerId), ie.set(1);
    }, ae = (W) => {
      if (W.pointerId !== Z?.id) return;
      const ce = (W.clientX - Z.x) / Z.scale, xe = Math.abs(W.clientY - Z.y);
      if (!Pd(Z.at, Z.moved) && xe > 10 && xe > Math.abs(ce) + 4)
        return ge = !0, T();
      if (!Z.moved && Math.abs(ce) < 4) return;
      Z.moved = !0;
      const A = Z.from + ce / V.current.travel, I = A < 0 ? A : A > 1 ? A - 1 : 0;
      ne.set(gs(A) + I / 22), X.set(A > 0.5 ? 1 : 0);
    }, re = (W) => {
      if (W.pointerId !== Z?.id) return;
      ge = !0;
      const { from: ce, x: xe, moved: A, box: I, scale: ue } = Z, ze = ce + (W.clientX - xe) / ue / V.current.travel, Te = W.clientY >= I.top - 24 && W.clientY <= I.bottom + 24;
      T(A ? ze > 0.5 : Te ? !V.current.checked : void 0);
    }, he = (W) => {
      Z && W.cancelable && Pd(Z.at, Z.moved) && W.preventDefault();
    }, K = () => {
      Z && (ge = !0, T());
    }, oe = () => {
      ge ? ge = !1 : U.disabled || V.current.setChecked(!V.current.checked);
    };
    return U.addEventListener("pointerdown", F), U.addEventListener("pointermove", ae), U.addEventListener("pointerup", re), U.addEventListener("pointercancel", K), U.addEventListener("lostpointercapture", K), U.addEventListener("touchmove", he, { passive: !1 }), U.addEventListener("click", oe), () => {
      $.current = null, O.current = null, be(), [
        ne,
        X,
        ie
      ].forEach((W) => W.stop()), le.destroy(), U.removeEventListener("pointerdown", F), U.removeEventListener("pointermove", ae), U.removeEventListener("pointerup", re), U.removeEventListener("pointercancel", K), U.removeEventListener("lostpointercapture", K), U.removeEventListener("touchmove", he), U.removeEventListener("click", oe);
    };
  }, []), N.useEffect(() => {
    f.disabled || O.current?.retry();
  }, [f.disabled]), /* @__PURE__ */ g.jsxs("button", {
    ref: v,
    type: "button",
    role: "switch",
    "aria-checked": R,
    className: it("lg-switch", u),
    ...f,
    children: [
      /* @__PURE__ */ g.jsx("span", {
        ref: h,
        className: "lg-switch-bed",
        "aria-hidden": !0,
        children: /* @__PURE__ */ g.jsx("span", {
          ref: y,
          className: "lg-switch-track",
          children: /* @__PURE__ */ g.jsx("span", {
            ref: p,
            className: "lg-switch-fill"
          })
        })
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: w,
        className: "lg-switch-bed lg-switch-inset",
        "aria-hidden": !0,
        children: /* @__PURE__ */ g.jsx("span", {
          className: "lg-switch-track",
          children: /* @__PURE__ */ g.jsx("span", {
            ref: x,
            className: "lg-switch-fill"
          })
        })
      }),
      /* @__PURE__ */ g.jsx("span", {
        ref: S,
        className: "lg-switch-thumb",
        "aria-hidden": !0,
        children: /* @__PURE__ */ g.jsx("span", {
          ref: E,
          className: "lg-thumb-face"
        })
      })
    ]
  });
}), H2 = /* @__PURE__ */ N.forwardRef(function({ title: o, subtitle: s, className: c, ...u }, f) {
  return /* @__PURE__ */ g.jsxs("div", {
    ref: f,
    className: it("lg-toolbar-title", c),
    ...u,
    children: [/* @__PURE__ */ g.jsx("span", {
      className: "lg-toolbar-title-text",
      children: o
    }), s != null && s !== !1 && /* @__PURE__ */ g.jsx("span", {
      className: "lg-toolbar-subtitle",
      children: s
    })]
  });
}), L2 = (r) => Array.isArray(r) && r.every((o) => o != null && typeof o == "object" && !N.isValidElement(o) && "label" in o);
function B2({ items: r }) {
  const o = N.useRef(null);
  return Ls(o), Al(o), /* @__PURE__ */ g.jsx("div", {
    ref: o,
    role: "group",
    className: "lg-glass lg-toolbar-group",
    children: r.map((s, c) => {
      const u = {
        className: "lg-toolbar-item",
        "aria-label": s.icon == null ? void 0 : s.label,
        title: s.icon == null ? void 0 : s.label,
        onClick: s.onSelect,
        children: s.icon ?? s.label
      };
      return s.href != null && !s.disabled ? /* @__PURE__ */ g.jsx("a", {
        href: s.href,
        target: s.target,
        rel: s.target === "_blank" ? "noopener" : void 0,
        draggable: !1,
        ...u
      }, c) : /* @__PURE__ */ g.jsx("button", {
        type: "button",
        "aria-pressed": s.pressed,
        disabled: s.disabled,
        ...u
      }, c);
    })
  });
}
const k2 = /* @__PURE__ */ N.forwardRef(function({ items: o, className: s, onKeyDown: c, ...u }, f) {
  const m = N.useRef(null);
  N.useImperativeHandle(f, () => m.current);
  const v = (h) => {
    if (c?.(h), h.defaultPrevented || !h.target.matches(".lg-toolbar-item")) return;
    const y = getComputedStyle(m.current).direction === "rtl" ? "ArrowLeft" : "ArrowRight", w = y === "ArrowLeft" ? "ArrowRight" : "ArrowLeft", p = h.key === y ? 1 : h.key === w ? -1 : 0, x = h.key === "Home" ? 0 : h.key === "End" ? -1 : null;
    if (!p && x === null) return;
    const S = [...m.current.querySelectorAll(".lg-toolbar-item:not(:disabled)")], E = x === null ? S[S.indexOf(h.target) + p] : S.at(x);
    E && (h.preventDefault(), E.focus());
  };
  return /* @__PURE__ */ g.jsx("div", {
    ref: m,
    role: "toolbar",
    className: it("lg-toolbar", s),
    onKeyDown: v,
    ...u,
    children: o.map((h, y) => h === "spacer" ? /* @__PURE__ */ g.jsx("span", { className: "lg-toolbar-spacer" }, y) : L2(h) ? /* @__PURE__ */ g.jsx(B2, { items: h }, y) : /* @__PURE__ */ g.jsx("div", {
      className: "lg-toolbar-slot",
      children: h
    }, y))
  });
});
Sx(Ex);
function q2() {
  const r = N.useRef(null);
  return N.useEffect(() => {
    const o = r.current;
    if (!o) return;
    const s = o.getContext("2d");
    if (!s) return;
    const c = window.matchMedia("(prefers-reduced-motion: reduce)").matches, u = (h) => {
      const y = o.clientWidth || window.innerWidth, w = o.clientHeight || window.innerHeight, p = Math.min(window.devicePixelRatio || 1, 2);
      (o.width !== Math.floor(y * p) || o.height !== Math.floor(w * p)) && (o.width = Math.floor(y * p), o.height = Math.floor(w * p)), s.setTransform(p, 0, 0, p, 0, 0);
      const x = s.createLinearGradient(0, 0, y, w);
      x.addColorStop(0, "#050810"), x.addColorStop(0.55, "#070d18"), x.addColorStop(1, "#04060c"), s.fillStyle = x, s.fillRect(0, 0, y, w);
      const S = (L, V, $, O, U) => {
        const C = s.createRadialGradient(L, V, 0, L, V, $);
        C.addColorStop(0, O.replace("ALPHA", String(U))), C.addColorStop(1, O.replace("ALPHA", "0")), s.fillStyle = C, s.fillRect(L - $, V - $, $ * 2, $ * 2);
      }, E = c ? 0 : h / 1e3, R = Math.max(y, w);
      S(
        y * 0.18 + Math.sin(E * 0.11) * y * 0.06,
        w * 0.22 + Math.cos(E * 0.09) * w * 0.05,
        R * 0.55,
        "rgba(34, 214, 184, ALPHA)",
        0.3
      ), S(
        y * 0.82 + Math.cos(E * 0.08) * y * 0.07,
        w * 0.3 + Math.sin(E * 0.12) * w * 0.06,
        R * 0.52,
        "rgba(88, 118, 255, ALPHA)",
        0.3
      ), S(
        y * 0.55 + Math.sin(E * 0.07 + 1.7) * y * 0.09,
        w * 0.85 + Math.cos(E * 0.1) * w * 0.04,
        R * 0.6,
        "rgba(186, 79, 255, ALPHA)",
        0.2
      ), S(
        y * 0.45,
        w * 0.55,
        R * 0.42,
        "rgba(20, 230, 170, ALPHA)",
        0.08
      );
      const z = s.createRadialGradient(
        y / 2,
        w / 2,
        Math.min(y, w) * 0.25,
        y / 2,
        w / 2,
        Math.max(y, w) * 0.75
      );
      z.addColorStop(0, "rgba(0,0,0,0)"), z.addColorStop(1, "rgba(0,0,0,0.55)"), s.fillStyle = z, s.fillRect(0, 0, y, w);
    };
    let f = 0, m = 0;
    const v = (h) => {
      c && f > 0 || (u(h), f += 1, c || (m = window.requestAnimationFrame(v)));
    };
    return m = window.requestAnimationFrame(v), () => {
      m && window.cancelAnimationFrame(m);
    };
  }, []), /* @__PURE__ */ g.jsx("canvas", { ref: r, className: "lg-aurora", "data-glisse-backdrop": "", "aria-hidden": "true" });
}
const G2 = "popopx.adminToken", Y2 = "popopx.apiBase", X2 = "studio_csrf", fv = "X-CSRF-Token", V2 = /* @__PURE__ */ new Set(["POST", "PUT", "PATCH", "DELETE"]);
class Tr extends Error {
  constructor(s, c) {
    super(c);
    Bp(this, "status");
    this.status = s;
  }
}
function $2() {
  try {
    localStorage.removeItem(G2), localStorage.removeItem(Y2);
  } catch {
  }
}
function Q2() {
  return window.location.origin.replace(/\/+$/, "");
}
function _r(r) {
  if (!r.startsWith("/") || r.startsWith("//"))
    throw new Tr(0, "管理 API 只允许同源路径");
  return Q2() + r;
}
function gv() {
  const r = document.cookie.match(new RegExp(`(?:^|;\\s*)${X2}=([^;]*)`));
  return r ? decodeURIComponent(r[1]) : "";
}
async function Qe(r, o = {}) {
  const s = (o.method || "GET").toUpperCase(), c = { "Content-Type": "application/json" };
  if (V2.has(s)) {
    const m = gv();
    m && (c[fv] = m);
  }
  const u = await fetch(_r(r), {
    method: s,
    headers: c,
    credentials: "same-origin",
    redirect: "error",
    body: o.body === void 0 ? void 0 : JSON.stringify(o.body)
  });
  let f = null;
  try {
    f = await u.json();
  } catch {
    f = null;
  }
  if (!u.ok) {
    u.status === 401 && window.dispatchEvent(new CustomEvent("lg-console-unauthorized"));
    const m = f && (f.description || f.detail && f.detail.description || f.detail);
    throw new Tr(
      u.status,
      String(m || u.statusText || "request failed")
    );
  }
  return f;
}
async function Z2(r) {
  const o = await fetch(_r("/api/admin/session/cookie"), {
    method: "POST",
    headers: { "X-Studio-Token": r },
    credentials: "same-origin",
    redirect: "error"
  });
  if (!o.ok)
    throw new Tr(o.status, "管理员令牌校验失败");
}
async function K2() {
  try {
    const r = gv();
    await fetch(_r("/api/admin/session/cookie"), {
      method: "DELETE",
      headers: r ? { [fv]: r } : {},
      credentials: "same-origin",
      redirect: "error"
    });
  } catch {
  }
}
async function J2() {
  try {
    const r = await fetch(_r("/api/admin/session"), {
      method: "GET",
      credentials: "same-origin",
      redirect: "error"
    });
    return r.status === 401 || !r.ok ? null : await r.json();
  } catch {
    return null;
  }
}
async function Um(r) {
  const o = await fetch(
    _r("/api/admin/audit-logs/export?format=" + r),
    { credentials: "same-origin", redirect: "error" }
  );
  if (!o.ok)
    throw o.status === 401 && window.dispatchEvent(new CustomEvent("lg-console-unauthorized")), new Tr(o.status, o.statusText || "export failed");
  const s = await o.blob(), c = URL.createObjectURL(s), u = document.createElement("a");
  u.href = c, u.download = "admin-audit." + r, document.body.appendChild(u), u.click(), u.remove(), URL.revokeObjectURL(c);
}
function At(r) {
  const { title: o, subtitle: s, actions: c, children: u, className: f } = r;
  return /* @__PURE__ */ g.jsxs(gf, { className: "lg-card" + (f ? " " + f : ""), style: { borderRadius: 22 }, children: [
    (o !== void 0 || c !== void 0) && /* @__PURE__ */ g.jsxs("div", { className: "lg-card-head", children: [
      /* @__PURE__ */ g.jsxs("div", { children: [
        o !== void 0 && /* @__PURE__ */ g.jsx("h2", { children: o }),
        s !== void 0 && /* @__PURE__ */ g.jsx("div", { className: "lg-sub", children: s })
      ] }),
      c !== void 0 && /* @__PURE__ */ g.jsx("div", { className: "lg-card-actions", children: c })
    ] }),
    u
  ] });
}
function Re(r) {
  return /* @__PURE__ */ g.jsx("span", { className: "lg-chip" + (r.tone ? " " + r.tone : ""), title: r.title, children: r.children });
}
function F2(r) {
  return /* @__PURE__ */ g.jsx("span", { className: "lg-dot" + (r.tone ? " " + r.tone : ""), "aria-hidden": "true" });
}
function br(r) {
  return /* @__PURE__ */ g.jsx("dl", { className: "lg-kv", children: r.items.map((o, s) => /* @__PURE__ */ g.jsxs("div", { children: [
    /* @__PURE__ */ g.jsx("dt", { children: o.label }),
    /* @__PURE__ */ g.jsx("dd", { dir: "auto", children: o.value })
  ] }, s)) });
}
function za(r) {
  return /* @__PURE__ */ g.jsx("div", { className: "lg-empty", children: r.children });
}
function pf(r) {
  const o = String(r || "").toLowerCase();
  if (o === "running" || o === "succeeded" || o === "success" || o === "workspace_cleanup") return "ok";
  if (o === "starting" || o === "provisioning" || o === "queued" || o === "created" || o === "awaiting_user" || o === "waiting" || o === "pending") return "warn";
  if (o === "error" || o === "failed" || o === "refused" || o === "cancelled" || o === "timeout" || o === "denied") return "bad";
}
function Rs(r) {
  const o = Number(r || 0);
  if (!o) return "—";
  try {
    return new Date(o * 1e3).toLocaleString();
  } catch {
    return "—";
  }
}
function W2(r) {
  const o = Math.max(0, Math.floor(Number(r || 0)));
  if (!o) return "—";
  const s = Math.floor(o / 86400), c = Math.floor(o % 86400 / 3600), u = Math.floor(o % 3600 / 60);
  return s ? s + "d " + c + "h" : c ? c + "h " + u + "m" : u + "m " + o % 60 + "s";
}
function zl(r) {
  return Number(r || 0).toLocaleString();
}
function hs(r, o = 10) {
  const s = String(r || "");
  return s.length <= o ? s || "—" : s.slice(0, o) + "…";
}
function Ke(r) {
  return r instanceof Error ? r.message : String(r);
}
function Cs(r) {
  return r.map((o) => ({
    value: String(o.id),
    label: String(o.display_name || o.name || o.id)
  }));
}
function I2(r) {
  const { bots: o, t: s, notify: c } = r, [u, f] = N.useState(null), [m, v] = N.useState([]), [h, y] = N.useState(!0), [w, p] = N.useState(""), [x, S] = N.useState(""), [E, R] = N.useState(""), [z, L] = N.useState("{}"), [V, $] = N.useState(!1), [O, U] = N.useState(""), [C, _] = N.useState(!1), [j, J] = N.useState(null), [Y, le] = N.useState(null), [P, de] = N.useState(!1), [me, se] = N.useState(!1), [ne, X] = N.useState(""), [ie, Z] = N.useState(null), [ge, Se] = N.useState(""), be = N.useCallback(async () => {
    const [A, I] = await Promise.all([
      Qe("/api/agent/orch"),
      Qe("/api/admin/audit-logs?limit=40")
    ]);
    f(A), v(Array.isArray(I.logs) ? I.logs : []);
  }, []);
  N.useEffect(() => {
    be().catch((A) => c(Ke(A), "bad"));
  }, [be, c]), N.useEffect(() => {
    if (!h) return;
    const A = window.setInterval(() => {
      be().catch(() => {
      });
    }, 5e3);
    return () => window.clearInterval(A);
  }, [h, be]);
  const He = N.useMemo(() => (Array.isArray(u?.capabilities) ? u.capabilities : []).filter((I) => I.available), [u]);
  N.useEffect(() => {
    o.length && (p((A) => o.some((I) => I.id === A) ? A : String(o[0].id)), S((A) => {
      if (o.some((ue) => ue.id === A) && A !== String(o[0].id)) return A;
      const I = o.find((ue) => ue.id !== String(o[0].id));
      return I ? String(I.id) : "";
    }));
  }, [o]), N.useEffect(() => {
    !E && He.length && R(String(He[0].capability));
  }, [E, He]);
  const T = Array.isArray(u?.grants) ? u.grants : [], F = Array.isArray(u?.tasks) ? u.tasks : [], ae = u?.ledger || {}, re = async () => {
    $(!0), U("");
    try {
      let A = {};
      z.trim() && (A = JSON.parse(z));
      const ue = (await Qe("/api/agent/orch/dispatch", {
        method: "POST",
        body: {
          origin_bot_id: w,
          target_bot_id: x,
          capability: E,
          args: A
        }
      })).task || {};
      U(`${ue.id || "?"} · ${ue.status || "?"}${ue.correlation_id ? " · " + ue.correlation_id : ""}`), c(s("msg_saved"), ue.status === "refused" ? "bad" : "ok"), be().catch(() => {
      });
    } catch (A) {
      U(Ke(A)), c(Ke(A), "bad");
    } finally {
      $(!1);
    }
  }, he = async (A, I, ue) => {
    try {
      I === "enabled" ? await Qe(`/api/agent/orch/grants/${A.id}/toggle?enabled=${ue}`, { method: "POST", body: {} }) : await Qe("/api/agent/orch/grants", {
        method: "POST",
        body: {
          origin_bot_id: A.origin_bot_id,
          target_bot_id: A.target_bot_id,
          capability: A.capability,
          max_hops: A.max_hops,
          max_concurrent: A.max_concurrent,
          timeout_seconds: A.timeout_seconds,
          enabled: !!A.enabled,
          require_approval: ue
        }
      }), be().catch(() => {
      });
    } catch (ze) {
      c(Ke(ze), "bad");
    }
  }, K = async () => {
    if (j)
      try {
        await Qe(`/api/agent/orch/grants/${j.id}/delete`, { method: "POST", body: {} }), J(null), c(s("msg_saved"), "ok"), be().catch(() => {
        });
      } catch (A) {
        c(Ke(A), "bad");
      }
  }, oe = async (A, I) => {
    Se(A.id);
    try {
      await Qe(`/api/v1/tasks/${encodeURIComponent(A.id)}/approve`, {
        method: "POST",
        body: { approved: I }
      }), c(`${s(I ? "orch_approve" : "a2a_decline")} · ${hs(A.id)}`, "ok"), be().catch(() => {
      });
    } catch (ue) {
      c(Ke(ue), "bad");
    } finally {
      Se("");
    }
  }, W = async (A) => {
    Se(A.id);
    try {
      await Qe(`/api/v1/tasks/${encodeURIComponent(A.id)}/cancel`, { method: "POST", body: {} }), c(`${s("orch_cancel")} · ${hs(A.id)}`, "ok"), be().catch(() => {
      });
    } catch (I) {
      c(Ke(I), "bad");
    } finally {
      Se("");
    }
  }, ce = async (A) => {
    de(!0), le(null);
    try {
      le(await Qe(`/api/v1/tasks/${encodeURIComponent(A.id)}`));
    } catch (I) {
      le({ error: Ke(I) });
    }
  }, xe = async () => {
    const A = ne.trim();
    if (A)
      try {
        Z(await Qe(`/api/agent/orch/replay?correlation_id=${encodeURIComponent(A)}`));
      } catch (I) {
        Z({ error: Ke(I) });
      }
  };
  return /* @__PURE__ */ g.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ g.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ g.jsxs("div", { children: [
        /* @__PURE__ */ g.jsx("h1", { children: s("nav_orch") }),
        /* @__PURE__ */ g.jsx("p", { className: "lg-view-sub", children: s("orch_policy") })
      ] }),
      /* @__PURE__ */ g.jsxs("div", { className: "lg-head-actions", children: [
        /* @__PURE__ */ g.jsxs("span", { className: "lg-live", children: [
          /* @__PURE__ */ g.jsx(ni, { "aria-label": "Live refresh", checked: h, onCheckedChange: y }),
          " Live"
        ] }),
        /* @__PURE__ */ g.jsx(Me, { onClick: () => be().catch((A) => c(Ke(A), "bad")), children: s("action_refresh") })
      ] })
    ] }),
    /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
      /* @__PURE__ */ g.jsxs(Re, { tone: "info", children: [
        "inflight ",
        Array.isArray(u?.inflight) ? u.inflight.length : 0
      ] }),
      /* @__PURE__ */ g.jsxs(Re, { children: [
        "tasks ",
        Number(ae.total || 0)
      ] }),
      /* @__PURE__ */ g.jsxs(Re, { tone: "ok", children: [
        "done ",
        Number(ae.by_status?.workspace_cleanup || 0) + Number(ae.by_status?.succeeded || 0)
      ] }),
      /* @__PURE__ */ g.jsxs(Re, { tone: "warn", children: [
        "awaiting ",
        Number(ae.by_status?.awaiting_user || 0)
      ] }),
      /* @__PURE__ */ g.jsxs(Re, { tone: "bad", children: [
        "refused ",
        Number(ae.by_status?.refused || 0)
      ] }),
      /* @__PURE__ */ g.jsxs(Re, { children: [
        "active grants ",
        Number(ae.active_grants || 0)
      ] }),
      T.some((A) => A.require_approval) && /* @__PURE__ */ g.jsx(Re, { tone: "warn", children: "manual approval on" })
    ] }),
    /* @__PURE__ */ g.jsxs("div", { className: "lg-grid orch", children: [
      /* @__PURE__ */ g.jsxs("div", { className: "lg-col", children: [
        /* @__PURE__ */ g.jsxs(
          At,
          {
            title: s("orch_grants"),
            subtitle: T.length ? s("orch_policy") : s("orch_no_grants"),
            actions: /* @__PURE__ */ g.jsx(Me, { size: "sm", variant: "filled", onClick: () => _(!0), children: s("orch_grant_add") }),
            children: [
              T.length === 0 && /* @__PURE__ */ g.jsx(za, { children: s("orch_no_grants") }),
              /* @__PURE__ */ g.jsx("div", { className: "lg-list", children: T.map((A) => /* @__PURE__ */ g.jsxs("div", { className: "lg-row", children: [
                /* @__PURE__ */ g.jsxs("div", { className: "lg-row-main", children: [
                  /* @__PURE__ */ g.jsxs("div", { className: "lg-row-title", children: [
                    /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: A.origin_bot_id }),
                    /* @__PURE__ */ g.jsx("span", { className: "lg-arrow", children: "→" }),
                    /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: A.target_bot_id })
                  ] }),
                  /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
                    /* @__PURE__ */ g.jsx(Re, { tone: "info", children: A.capability }),
                    /* @__PURE__ */ g.jsx(Re, { children: `hops ${A.max_hops} · conc ${A.max_concurrent} · ${A.timeout_seconds}s` })
                  ] })
                ] }),
                /* @__PURE__ */ g.jsxs("div", { className: "lg-row-controls", children: [
                  /* @__PURE__ */ g.jsxs("label", { className: "lg-toggle", children: [
                    /* @__PURE__ */ g.jsx(
                      ni,
                      {
                        "aria-label": `Grant ${A.id} enabled`,
                        checked: !!A.enabled,
                        onCheckedChange: (I) => he(A, "enabled", I)
                      }
                    ),
                    /* @__PURE__ */ g.jsx("span", { children: A.enabled ? s("action_enable") : s("action_disable") })
                  ] }),
                  /* @__PURE__ */ g.jsxs("label", { className: "lg-toggle", children: [
                    /* @__PURE__ */ g.jsx(
                      ni,
                      {
                        "aria-label": `Grant ${A.id} requires approval`,
                        checked: !!A.require_approval,
                        onCheckedChange: (I) => he(A, "require_approval", I)
                      }
                    ),
                    /* @__PURE__ */ g.jsx("span", { children: s("workflow_awaiting") })
                  ] }),
                  /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => J(A), children: s("orch_revoke") })
                ] })
              ] }, A.id)) })
            ]
          }
        ),
        /* @__PURE__ */ g.jsxs(At, { title: s("orch_dispatch"), subtitle: s("orch_origin") + " → " + s("orch_target"), children: [
          /* @__PURE__ */ g.jsxs("div", { className: "lg-form", children: [
            /* @__PURE__ */ g.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: s("orch_origin") }),
              /* @__PURE__ */ g.jsx(Na, { "aria-label": s("orch_origin"), items: Cs(o), value: w, onValueChange: p })
            ] }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: s("orch_target") }),
              /* @__PURE__ */ g.jsx(Na, { "aria-label": s("orch_target"), items: Cs(o), value: x, onValueChange: S })
            ] })
          ] }),
          /* @__PURE__ */ g.jsxs("div", { className: "lg-form", children: [
            /* @__PURE__ */ g.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: s("orch_capability") }),
              /* @__PURE__ */ g.jsx(
                Na,
                {
                  "aria-label": s("orch_capability"),
                  items: He.map((A) => ({ value: String(A.capability), label: String(A.capability) })),
                  value: E,
                  onValueChange: R
                }
              )
            ] }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "args JSON" }),
              /* @__PURE__ */ g.jsx(
                gl,
                {
                  "aria-label": "args JSON",
                  value: z,
                  onValueChange: L,
                  placeholder: '{"prompt": "hi"}'
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ g.jsxs("div", { className: "lg-card-foot", children: [
            /* @__PURE__ */ g.jsx(
              Me,
              {
                variant: "filled",
                loading: V,
                disabled: !w || !x || w === x || !E,
                onClick: re,
                children: s("orch_dispatch")
              }
            ),
            w && x && w === x && /* @__PURE__ */ g.jsx("span", { className: "lg-note", children: s("orch_same_bot") }),
            O && /* @__PURE__ */ g.jsx("span", { className: "lg-mono lg-note", dir: "auto", children: O })
          ] })
        ] }),
        /* @__PURE__ */ g.jsxs(
          At,
          {
            title: s("a2a_audit"),
            subtitle: "admin_audit_logs · newest first",
            actions: /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => be().catch(() => {
            }), children: s("action_refresh") }),
            children: [
              /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
                /* @__PURE__ */ g.jsx(
                  gl,
                  {
                    "aria-label": "Correlation id",
                    value: ne,
                    onValueChange: X,
                    placeholder: "correlation_id"
                  }
                ),
                /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => {
                  se(!0), xe();
                }, children: s("orch_replay") })
              ] }),
              /* @__PURE__ */ g.jsxs("div", { className: "lg-scrollbox", children: [
                m.length === 0 && /* @__PURE__ */ g.jsx(za, { children: s("a2a_empty") }),
                m.map((A) => /* @__PURE__ */ g.jsxs("div", { className: "lg-feed-row", children: [
                  /* @__PURE__ */ g.jsx("span", { className: "lg-mono lg-feed-time", dir: "auto", children: Rs(A.created_at || A.ts) }),
                  /* @__PURE__ */ g.jsx("span", { className: "lg-feed-action", children: A.action }),
                  /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: A.bot_id || A.target || "—" }),
                  /* @__PURE__ */ g.jsx("span", { className: "lg-note", children: (A.fields || []).join(", ") })
                ] }, A.id))
              ] })
            ]
          }
        )
      ] }),
      /* @__PURE__ */ g.jsxs("div", { className: "lg-col", children: [
        /* @__PURE__ */ g.jsxs(
          At,
          {
            title: s("orch_tasks"),
            subtitle: "sqlite ledger · one row per dispatch",
            actions: /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => be().catch(() => {
            }), children: s("action_refresh") }),
            children: [
              F.length === 0 && /* @__PURE__ */ g.jsx(za, { children: s("orch_empty") }),
              /* @__PURE__ */ g.jsx("div", { className: "lg-scrollbox tall", children: F.map((A) => {
                const I = A.status === "awaiting_user", ue = ["running", "created", "queued", "pending"].includes(String(A.status));
                return /* @__PURE__ */ g.jsxs("div", { className: "lg-row", children: [
                  /* @__PURE__ */ g.jsxs("div", { className: "lg-row-main", children: [
                    /* @__PURE__ */ g.jsxs("div", { className: "lg-row-title", children: [
                      /* @__PURE__ */ g.jsx("button", { type: "button", className: "lg-link mono", onClick: () => ce(A), children: hs(A.id, 12) }),
                      /* @__PURE__ */ g.jsx(Re, { tone: pf(String(A.status)), children: A.status }),
                      /* @__PURE__ */ g.jsx(Re, { tone: "info", children: A.capability })
                    ] }),
                    /* @__PURE__ */ g.jsxs("div", { className: "lg-note lg-mono", dir: "auto", children: [
                      A.origin_bot_id,
                      " → ",
                      A.target_bot_id,
                      " · ",
                      Rs(A.created_at),
                      A.correlation_id ? ` · ${hs(A.correlation_id, 14)}` : ""
                    ] }),
                    A.error && /* @__PURE__ */ g.jsx("div", { className: "lg-error", children: String(A.error) })
                  ] }),
                  /* @__PURE__ */ g.jsxs("div", { className: "lg-row-controls", children: [
                    I && /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
                      /* @__PURE__ */ g.jsx(
                        Me,
                        {
                          size: "sm",
                          variant: "filled",
                          loading: ge === A.id,
                          onClick: () => oe(A, !0),
                          children: s("orch_approve")
                        }
                      ),
                      /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: ge === A.id, onClick: () => oe(A, !1), children: s("a2a_decline") })
                    ] }),
                    ue && /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: ge === A.id, onClick: () => W(A), children: s("orch_cancel") })
                  ] })
                ] }, A.id);
              }) })
            ]
          }
        ),
        /* @__PURE__ */ g.jsxs(At, { title: s("orch_caps"), subtitle: s("orch_policy"), children: [
          /* @__PURE__ */ g.jsx("div", { className: "lg-chips", children: He.map((A) => /* @__PURE__ */ g.jsx(Re, { tone: A.writes ? "warn" : void 0, title: A.summary, children: A.capability }, A.capability)) }),
          u?.limits && /* @__PURE__ */ g.jsx(
            br,
            {
              items: [
                { label: "Max hops", value: u.limits.max_hops },
                { label: "Concurrency", value: u.limits.max_concurrent },
                { label: "Fanout", value: u.limits.max_fanout },
                { label: "Timeout", value: `${u.limits.timeout_min_seconds}–${u.limits.timeout_max_seconds}s` }
              ]
            }
          )
        ] })
      ] })
    ] }),
    /* @__PURE__ */ g.jsx(
      P2,
      {
        open: C,
        bots: o,
        capabilities: He,
        t: s,
        onClose: () => _(!1),
        onSaved: () => {
          _(!1), c(s("msg_saved"), "ok"), be().catch(() => {
          });
        },
        notify: c
      }
    ),
    /* @__PURE__ */ g.jsx(
      Ss,
      {
        open: j !== null,
        onOpenChange: (A) => {
          A || J(null);
        },
        title: s("orch_revoke") + " ?",
        description: j ? `${j.origin_bot_id} → ${j.target_bot_id} · ${j.capability}` : "",
        actions: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => J(null), children: s("action_cancel") }),
          /* @__PURE__ */ g.jsx(Me, { destructive: !0, onClick: K, children: s("orch_revoke") })
        ] })
      }
    ),
    /* @__PURE__ */ g.jsx(
      ri,
      {
        open: P,
        onOpenChange: de,
        title: "Task detail",
        footer: /* @__PURE__ */ g.jsx(Me, { onClick: () => de(!1), children: s("action_cancel") }),
        children: Y ? /* @__PURE__ */ g.jsx("pre", { className: "lg-json", dir: "ltr", children: JSON.stringify(Y, null, 2) }) : /* @__PURE__ */ g.jsx(Id, { "aria-label": "Loading task" })
      }
    ),
    /* @__PURE__ */ g.jsx(
      ri,
      {
        open: me,
        onOpenChange: se,
        title: s("orch_replay"),
        footer: /* @__PURE__ */ g.jsx(Me, { onClick: () => se(!1), children: s("action_cancel") }),
        children: ie ? /* @__PURE__ */ g.jsx("pre", { className: "lg-json", dir: "ltr", children: JSON.stringify(ie, null, 2) }) : /* @__PURE__ */ g.jsx(Id, { "aria-label": "Loading replay" })
      }
    )
  ] });
}
function P2(r) {
  const { open: o, bots: s, capabilities: c, t: u, onClose: f, onSaved: m, notify: v } = r, [h, y] = N.useState(""), [w, p] = N.useState(""), [x, S] = N.useState(""), [E, R] = N.useState(1), [z, L] = N.useState(4), [V, $] = N.useState("20"), [O, U] = N.useState(!1), [C, _] = N.useState(!1);
  N.useEffect(() => {
    !o || !s.length || (y((J) => s.some((Y) => Y.id === J) ? J : String(s[0].id)), p((J) => {
      if (s.some((le) => le.id === J) && J !== String(s[0]?.id)) return J;
      const Y = s.find((le) => le.id !== String(s[0]?.id));
      return Y ? String(Y.id) : "";
    }));
  }, [o, s]), N.useEffect(() => {
    c.length && !c.some((J) => J.capability === x) && S(String(c[0].capability));
  }, [c, x]);
  const j = async () => {
    _(!0);
    try {
      await Qe("/api/agent/orch/grants", {
        method: "POST",
        body: {
          origin_bot_id: h,
          target_bot_id: w,
          capability: x,
          max_hops: E,
          max_concurrent: z,
          timeout_seconds: Number(V) || 20,
          enabled: !0,
          require_approval: O
        }
      }), m();
    } catch (J) {
      v(Ke(J), "bad");
    } finally {
      _(!1);
    }
  };
  return /* @__PURE__ */ g.jsx(
    ri,
    {
      open: o,
      onOpenChange: (J) => {
        J || f();
      },
      title: u("orch_grant_add"),
      footer: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
        /* @__PURE__ */ g.jsx(Me, { onClick: f, children: u("action_cancel") }),
        /* @__PURE__ */ g.jsx(Me, { variant: "filled", loading: C, disabled: !h || !w || h === w || !x, onClick: j, children: u("action_save") })
      ] }),
      children: /* @__PURE__ */ g.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_origin") }),
        /* @__PURE__ */ g.jsx(Na, { "aria-label": u("orch_origin"), items: Cs(s), value: h, onValueChange: y }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_target") }),
        /* @__PURE__ */ g.jsx(Na, { "aria-label": u("orch_target"), items: Cs(s), value: w, onValueChange: p }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_capability") }),
        /* @__PURE__ */ g.jsx(
          Na,
          {
            "aria-label": u("orch_capability"),
            items: c.map((J) => ({ value: String(J.capability), label: String(J.capability) })),
            value: x,
            onValueChange: S
          }
        ),
        /* @__PURE__ */ g.jsxs("div", { className: "lg-form", children: [
          /* @__PURE__ */ g.jsxs("div", { children: [
            /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_hops") }),
            /* @__PURE__ */ g.jsx(Om, { "aria-label": u("orch_hops"), value: E, onValueChange: R, min: 1, max: 8 })
          ] }),
          /* @__PURE__ */ g.jsxs("div", { children: [
            /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_concurrent") }),
            /* @__PURE__ */ g.jsx(Om, { "aria-label": u("orch_concurrent"), value: z, onValueChange: L, min: 1, max: 16 })
          ] }),
          /* @__PURE__ */ g.jsxs("div", { className: "lg-grow", children: [
            /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: u("orch_timeout") }),
            /* @__PURE__ */ g.jsx(gl, { "aria-label": u("orch_timeout"), value: V, onValueChange: $ })
          ] })
        ] }),
        /* @__PURE__ */ g.jsxs("label", { className: "lg-toggle", children: [
          /* @__PURE__ */ g.jsx(ni, { "aria-label": u("workflow_awaiting"), checked: O, onCheckedChange: U }),
          /* @__PURE__ */ g.jsx("span", { children: u("workflow_awaiting") })
        ] })
      ] })
    }
  );
}
function ew(r) {
  const { scope: o, t: s } = r;
  if (!o) return /* @__PURE__ */ g.jsx(Re, { children: "scope…" });
  if (o.error) return /* @__PURE__ */ g.jsx(Re, { tone: "bad", children: `capp_t ${o.error}` });
  if (!o.scoped)
    return /* @__PURE__ */ g.jsx(Re, { tone: "info", title: "No capp_t declaration: every privileged capability is refused by default.", children: "Default-deny" });
  const c = Array.isArray(o.grants) ? o.grants : [];
  return /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
    c.length === 0 && /* @__PURE__ */ g.jsx(Re, { tone: "info", children: "Default-deny" }),
    c.map((u, f) => {
      const m = String(u.pattern || ""), v = `${u.domain}.${u.action}` + (m && m !== "*" ? ` · ${m}` : "");
      return /* @__PURE__ */ g.jsx(Re, { tone: "ok", title: o.capp_t, children: v }, f);
    })
  ] });
}
function tw(r) {
  const { overview: o, botsData: s, scopes: c, t: u, reload: f, notify: m } = r, [v, h] = N.useState({}), y = s?.bots || [], w = s?.runtime?.bots, p = Array.isArray(w) ? w : [], x = (E) => p.find((R) => R.bot_id === E) || {}, S = async (E, R) => {
    h((z) => ({ ...z, [E]: R }));
    try {
      await Qe(`/api/admin/bots/${encodeURIComponent(E)}/${R}`, { method: "POST", body: {} }), m(`${R} · ${E.slice(0, 10)}`, "ok"), f();
    } catch (z) {
      m(Ke(z), "bad");
    } finally {
      h((z) => {
        const L = { ...z };
        return delete L[E], L;
      });
    }
  };
  return /* @__PURE__ */ g.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ g.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ g.jsxs("div", { children: [
        /* @__PURE__ */ g.jsx("h1", { children: u("nav_dashboard") }),
        /* @__PURE__ */ g.jsxs("p", { className: "lg-view-sub", children: [
          "Live state of every ",
          /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: "popopx-cli" }),
          " instance: connection, loopback control port, runtime counters and the capability scope that gates it."
        ] })
      ] }),
      /* @__PURE__ */ g.jsx(Me, { onClick: f, children: u("action_refresh") })
    ] }),
    /* @__PURE__ */ g.jsx("div", { className: "lg-grid bots", children: y.map((E) => {
      const R = String(E.id || ""), z = x(R), L = !!(z.running && z.connected), V = String(z.state || E.status || "stopped"), $ = c[R];
      return /* @__PURE__ */ g.jsxs(
        At,
        {
          title: E.display_name || E.name || R,
          subtitle: /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: R }),
          actions: /* @__PURE__ */ g.jsx(Re, { tone: pf(V), children: V }),
          children: [
            /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
              /* @__PURE__ */ g.jsxs(Re, { title: u("field_port"), children: [
                "port ",
                E.port
              ] }),
              /* @__PURE__ */ g.jsx(Re, { tone: L ? "ok" : "warn", children: L ? "connected" : "offline" }),
              /* @__PURE__ */ g.jsx(Re, { children: z && z.provisioned ? "provisioned" : "unprovisioned" }),
              z && z.pid ? /* @__PURE__ */ g.jsxs(Re, { children: [
                "pid ",
                z.pid
              ] }) : null
            ] }),
            /* @__PURE__ */ g.jsx(
              br,
              {
                items: [
                  { label: "Uptime", value: W2(z.uptime) },
                  { label: u("dash_events", "Events"), value: zl(z.events) },
                  { label: "Commands", value: zl(z.commands) },
                  { label: "Reconnects", value: zl(z.reconnects) },
                  { label: "Restarts", value: zl(z.restarts) },
                  { label: "Scoped", value: $ ? $.scoped ? "capp_t" : "yes · deny" : "…" }
                ]
              }
            ),
            /* @__PURE__ */ g.jsx("div", { className: "lg-chips", children: /* @__PURE__ */ g.jsx(ew, { scope: $, t: u }) }),
            z.last_error && /* @__PURE__ */ g.jsx("p", { className: "lg-error", children: z.last_error }),
            /* @__PURE__ */ g.jsx("div", { className: "lg-card-foot", children: z.running ? /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
              /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: v[R] === "stop", onClick: () => S(R, "stop"), children: u("action_stop") }),
              /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: v[R] === "restart", onClick: () => S(R, "restart"), children: u("action_restart") })
            ] }) : /* @__PURE__ */ g.jsx(Me, { size: "sm", variant: "filled", loading: v[R] === "start", onClick: () => S(R, "start"), children: u("action_start") }) })
          ]
        },
        R
      );
    }) }),
    y.length === 0 && /* @__PURE__ */ g.jsx(At, { title: u("nav_bots"), children: /* @__PURE__ */ g.jsx(za, { children: u("bots_empty") }) }),
    o && /* @__PURE__ */ g.jsxs("div", { className: "lg-grid two", children: [
      /* @__PURE__ */ g.jsxs(At, { title: u("dash_messages"), subtitle: "incoming / outgoing across the ledger", children: [
        /* @__PURE__ */ g.jsx(
          br,
          {
            items: [
              { label: "Incoming", value: zl(o.messages?.incoming) },
              { label: "Outgoing", value: zl(o.messages?.outgoing) },
              { label: "Bots", value: zl(o.bots?.total) },
              { label: "Running", value: zl(o.running) }
            ]
          }
        ),
        /* @__PURE__ */ g.jsx("div", { className: "lg-chips", children: Object.entries(o.messages?.breakdown || {}).map(([E, R]) => /* @__PURE__ */ g.jsx(Re, { children: `${E} · ${zl(R)}` }, E)) })
      ] }),
      /* @__PURE__ */ g.jsxs(At, { title: "Runtime", subtitle: `updated ${Rs(Date.now() / 1e3)}`, children: [
        /* @__PURE__ */ g.jsx(
          br,
          {
            items: [
              { label: "App", value: o.app || "—" },
              { label: "Version", value: o.version || "—" },
              { label: "Locale", value: o.locale || "—" },
              { label: "CLI", value: o.cli_present ? "present" : "missing" }
            ]
          }
        ),
        (o.warnings || []).map((E, R) => /* @__PURE__ */ g.jsx("p", { className: "lg-note", children: E }, R)),
        (o.gateway_errors || []).slice(-3).map((E, R) => /* @__PURE__ */ g.jsx("p", { className: "lg-error", children: String(E) }, R))
      ] })
    ] })
  ] });
}
function lw(r) {
  const { bots: o, status: s, t: c, notify: u } = r, [f, m] = N.useState(null), [v, h] = N.useState([]), [y, w] = N.useState({}), [p, x] = N.useState([]), [S, E] = N.useState([]), [R, z] = N.useState(""), [L, V] = N.useState({}), [$, O] = N.useState({}), [U, C] = N.useState({}), [_, j] = N.useState(!1), [J, Y] = N.useState(null), [le, P] = N.useState(null), [de, me] = N.useState(null), [se, ne] = N.useState(null), [X, ie] = N.useState(""), Z = N.useCallback(async () => {
    const [K, oe] = await Promise.all([
      Qe("/api/admin/config"),
      Qe("/api/admin/plugins")
    ]);
    m(K), h(Array.isArray(oe.plugins) ? oe.plugins : []), w(oe.failures || {});
    try {
      const xe = await Qe("/api/admin/providers");
      x(Array.isArray(xe.providers) ? xe.providers : []), E(Array.isArray(xe.kinds) ? xe.kinds : []), z("");
    } catch (xe) {
      x([]), z(Ke(xe));
    }
    const W = {}, ce = {};
    await Promise.all(
      o.map(async (xe) => {
        const A = String(xe.id);
        try {
          W[A] = await Qe(`/api/admin/bots/${encodeURIComponent(A)}/scope`);
        } catch {
        }
        try {
          ce[A] = await Qe(`/api/admin/tokens/${encodeURIComponent(A)}`);
        } catch {
        }
      })
    ), V(W), O((xe) => {
      const A = {};
      for (const I of o) {
        const ue = String(I.id);
        A[ue] = xe[ue] !== void 0 ? xe[ue] : String(W[ue]?.capp_t || "");
      }
      return A;
    }), C(ce);
  }, [o]);
  N.useEffect(() => {
    Z().catch((K) => u(Ke(K), "bad"));
  }, [Z, u]);
  const ge = async (K) => {
    ie("scope:" + K);
    try {
      await Qe(`/api/admin/bots/${encodeURIComponent(K)}/scope`, {
        method: "PUT",
        body: { capp_t: $[K] ?? "" }
      }), u(c("msg_saved"), "ok"), Z().catch(() => {
      });
    } catch (oe) {
      u(Ke(oe), "bad");
    } finally {
      ie("");
    }
  }, Se = async (K, oe) => {
    ie("plugin:" + K.plugin_id);
    try {
      await Qe(`/api/admin/plugins/${encodeURIComponent(K.plugin_id)}`, {
        method: "PATCH",
        body: { enabled: oe }
      }), Z().catch(() => {
      });
    } catch (W) {
      u(Ke(W), "bad");
    } finally {
      ie("");
    }
  }, be = async () => {
    if (J) {
      ie("rotate:" + J.id);
      try {
        const K = await Qe(`/api/admin/tokens/${encodeURIComponent(J.id)}/rotate`, {
          method: "POST",
          body: {}
        });
        Y(null), ne({ bot: String(J.id), token: String(K.bot_token || "") }), Z().catch(() => {
        });
      } catch (K) {
        u(Ke(K), "bad");
      } finally {
        ie("");
      }
    }
  }, He = async () => {
    if (le) {
      ie("revoke:" + le.id);
      try {
        await Qe(`/api/admin/tokens/${encodeURIComponent(le.id)}/revoke`, {
          method: "POST",
          body: {}
        }), P(null), u(c("msg_saved"), "ok"), Z().catch(() => {
        });
      } catch (K) {
        u(Ke(K), "bad");
      } finally {
        ie("");
      }
    }
  }, T = async (K, oe) => {
    ie("provider:" + K.id);
    try {
      await Qe(`/api/admin/providers/${encodeURIComponent(K.id)}`, {
        method: "POST",
        body: { enabled: oe }
      }), Z().catch(() => {
      });
    } catch (W) {
      u(Ke(W), "bad");
    } finally {
      ie("");
    }
  }, F = async (K) => {
    ie("probe:" + K.id);
    try {
      const oe = await Qe(`/api/admin/providers/${encodeURIComponent(K.id)}/probe`, {
        method: "POST",
        body: {}
      });
      u(`${K.name}: ${JSON.stringify(oe).slice(0, 180)}`, "ok"), Z().catch(() => {
      });
    } catch (oe) {
      u(Ke(oe), "bad");
    } finally {
      ie("");
    }
  }, ae = async () => {
    if (de) {
      ie("delete-provider:" + de.id);
      try {
        await Qe(`/api/admin/providers/${encodeURIComponent(de.id)}`, { method: "DELETE" }), me(null), u(c("msg_saved"), "ok"), Z().catch(() => {
        });
      } catch (K) {
        u(Ke(K), "bad");
      } finally {
        ie("");
      }
    }
  }, re = async () => {
    if (se)
      try {
        await navigator.clipboard.writeText(se.token), u(c("action_copy"), "ok");
      } catch (K) {
        u(Ke(K), "bad");
      }
  }, he = [
    ...Array.isArray(f?.warnings) ? f.warnings : [],
    ...Array.isArray(f?.permission_warnings) ? f.permission_warnings : []
  ];
  return /* @__PURE__ */ g.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ g.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ g.jsxs("div", { children: [
        /* @__PURE__ */ g.jsx("h1", { children: "Instance & security" }),
        /* @__PURE__ */ g.jsx("p", { className: "lg-view-sub", children: "Loopback control ports (5230–5299), default-deny capability scopes, plugin switches, provider keys and Bot token rotation — everything here stays on this machine." })
      ] }),
      /* @__PURE__ */ g.jsx(Me, { onClick: () => Z().catch((K) => u(Ke(K), "bad")), children: c("action_refresh") })
    ] }),
    f && /* @__PURE__ */ g.jsxs(At, { title: "Studio configuration", subtitle: "GET /api/admin/config", children: [
      /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
        /* @__PURE__ */ g.jsx(Re, { tone: f.loopback_only ? "ok" : "bad", children: `${f.host}:${f.port}` }),
        /* @__PURE__ */ g.jsx(Re, { tone: f.loopback_only ? "ok" : "bad", children: f.loopback_only ? "loopback only" : "LAN exposed" }),
        /* @__PURE__ */ g.jsx(Re, { tone: f.allow_lan ? "warn" : "ok", children: f.allow_lan ? "allow_lan on" : "allow_lan off" }),
        /* @__PURE__ */ g.jsx(Re, { children: `ws ${f.ws_port_base}–${f.ws_port_max} · 127.0.0.1` }),
        /* @__PURE__ */ g.jsx(Re, { tone: f.token_configured ? "ok" : "bad", children: f.token_configured ? `admin token ${f.token_masked}` : "admin token missing" }),
        /* @__PURE__ */ g.jsx(Re, { tone: f.cli_present ? "ok" : "warn", children: f.cli_present ? "popopx-cli present" : "popopx-cli missing" }),
        s?.schema_version !== void 0 && /* @__PURE__ */ g.jsx(Re, { children: `schema v${s.schema_version}` })
      ] }),
      /* @__PURE__ */ g.jsx(
        br,
        {
          items: [
            { label: "Data dir", value: /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: f.data_dir }) },
            { label: "CLI binary", value: /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: f.cli_bin_path }) },
            { label: "Default locale", value: f.default_locale || "en" }
          ]
        }
      ),
      he.length > 0 && /* @__PURE__ */ g.jsx("div", { className: "lg-stack", children: he.map((K, oe) => /* @__PURE__ */ g.jsx("p", { className: "lg-warn", children: K }, oe)) })
    ] }),
    /* @__PURE__ */ g.jsx("div", { className: "lg-grid bots", children: o.map((K) => {
      const oe = String(K.id), W = L[oe], ce = U[oe], xe = $[oe] ?? "";
      return /* @__PURE__ */ g.jsxs(
        At,
        {
          title: K.display_name || K.name || oe,
          subtitle: /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: oe }),
          actions: /* @__PURE__ */ g.jsx(Re, { tone: pf(String(K.status || "draft")), children: String(K.status || "draft") }),
          children: [
            /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
              /* @__PURE__ */ g.jsxs(Re, { title: c("field_port"), children: [
                "port ",
                K.port
              ] }),
              /* @__PURE__ */ g.jsx(Re, { tone: "ok", children: "127.0.0.1 only" }),
              /* @__PURE__ */ g.jsx(Re, { tone: W?.scoped ? "ok" : "info", children: W?.scoped ? "capp_t allowlist" : "default-deny" })
            ] }),
            W?.error && /* @__PURE__ */ g.jsx("p", { className: "lg-error", children: `capp_t ${W.error}` }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-chips", children: [
              (W?.grants || []).length === 0 && /* @__PURE__ */ g.jsx(Re, { tone: "info", children: "no grants" }),
              (W?.grants || []).map((A, I) => /* @__PURE__ */ g.jsx(Re, { tone: "ok", children: `${A.domain}.${A.action}${A.pattern && A.pattern !== "*" ? " · " + A.pattern : ""}` }, I))
            ] }),
            /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "capp_t capability scope" }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-form", children: [
              /* @__PURE__ */ g.jsx("div", { className: "lg-grow", children: /* @__PURE__ */ g.jsx(
                gl,
                {
                  "aria-label": "capp_t",
                  value: xe,
                  onValueChange: (A) => O((I) => ({ ...I, [oe]: A })),
                  placeholder: "empty = default-deny"
                }
              ) }),
              /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: X === "scope:" + oe, onClick: () => ge(oe), children: c("action_save") })
            ] }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-row", children: [
              /* @__PURE__ */ g.jsxs("div", { className: "lg-row-main", children: [
                /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: c("field_token") }),
                /* @__PURE__ */ g.jsxs("div", { className: "lg-mono", dir: "auto", children: [
                  ce ? ce.token_masked : "…",
                  ce?.revoked && /* @__PURE__ */ g.jsx(Re, { tone: "bad", children: "revoked" })
                ] }),
                ce?.updated_at ? /* @__PURE__ */ g.jsx("div", { className: "lg-note", children: Rs(ce.updated_at) }) : null
              ] }),
              /* @__PURE__ */ g.jsxs("div", { className: "lg-row-controls", children: [
                /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => Y(K), children: "Rotate" }),
                /* @__PURE__ */ g.jsx(Me, { size: "sm", destructive: !0, onClick: () => P(K), children: "Revoke" })
              ] })
            ] })
          ]
        },
        oe
      );
    }) }),
    o.length === 0 && /* @__PURE__ */ g.jsx(At, { title: c("nav_bots"), children: /* @__PURE__ */ g.jsx(za, { children: c("bots_empty") }) }),
    /* @__PURE__ */ g.jsxs("div", { className: "lg-grid two", children: [
      /* @__PURE__ */ g.jsxs(At, { title: c("nav_plugins"), subtitle: "PATCH /api/admin/plugins/{id}", children: [
        v.length === 0 && /* @__PURE__ */ g.jsx(za, { children: "No plugins loaded." }),
        v.map((K) => /* @__PURE__ */ g.jsxs("div", { className: "lg-row", children: [
          /* @__PURE__ */ g.jsxs("div", { className: "lg-row-main", children: [
            /* @__PURE__ */ g.jsxs("div", { className: "lg-row-title", children: [
              /* @__PURE__ */ g.jsx("strong", { children: K.name || K.plugin_id }),
              /* @__PURE__ */ g.jsx(Re, { children: K.scope || "shared" }),
              /* @__PURE__ */ g.jsx(Re, { tone: "info", children: K.plugin_id })
            ] }),
            /* @__PURE__ */ g.jsxs("div", { className: "lg-note", children: [
              "processed ",
              K.processed ?? 0,
              " · replied ",
              K.replied ?? 0,
              " · denied ",
              K.denied ?? 0,
              " · errors ",
              K.errors ?? 0
            ] }),
            (K.last_error || y[K.plugin_id]) && /* @__PURE__ */ g.jsx("div", { className: "lg-error", children: K.last_error || y[K.plugin_id] })
          ] }),
          /* @__PURE__ */ g.jsx("div", { className: "lg-row-controls", children: /* @__PURE__ */ g.jsxs("label", { className: "lg-toggle", children: [
            /* @__PURE__ */ g.jsx(
              ni,
              {
                "aria-label": `${K.plugin_id} enabled`,
                checked: !!K.enabled,
                onCheckedChange: (oe) => Se(K, oe)
              }
            ),
            /* @__PURE__ */ g.jsx("span", { children: K.enabled ? c("action_enable") : c("action_disable") })
          ] }) })
        ] }, K.plugin_id))
      ] }),
      /* @__PURE__ */ g.jsxs(
        At,
        {
          title: "Model providers",
          subtitle: "Keys are masked at rest and only the last 4 characters are returned.",
          actions: /* @__PURE__ */ g.jsx(Me, { size: "sm", variant: "filled", onClick: () => j(!0), children: "Add provider" }),
          children: [
            R && /* @__PURE__ */ g.jsx(za, { children: R }),
            !R && p.length === 0 && /* @__PURE__ */ g.jsx(za, { children: "No provider configured yet." }),
            p.map((K) => /* @__PURE__ */ g.jsxs("div", { className: "lg-row", children: [
              /* @__PURE__ */ g.jsxs("div", { className: "lg-row-main", children: [
                /* @__PURE__ */ g.jsxs("div", { className: "lg-row-title", children: [
                  /* @__PURE__ */ g.jsx("strong", { children: K.name }),
                  /* @__PURE__ */ g.jsx(Re, { tone: "info", children: K.kind }),
                  K.model && /* @__PURE__ */ g.jsx(Re, { children: K.model }),
                  /* @__PURE__ */ g.jsx(Re, { tone: K.enabled ? "ok" : void 0, children: K.enabled ? "enabled" : "disabled" })
                ] }),
                /* @__PURE__ */ g.jsxs("div", { className: "lg-note lg-mono", dir: "auto", children: [
                  K.base_url || "default endpoint",
                  " · ",
                  K.api_key || "no key",
                  K.last_probe_status ? ` · probe ${K.last_probe_status}` : ""
                ] })
              ] }),
              /* @__PURE__ */ g.jsxs("div", { className: "lg-row-controls", children: [
                /* @__PURE__ */ g.jsx(
                  ni,
                  {
                    "aria-label": `${K.name} enabled`,
                    checked: !!K.enabled,
                    onCheckedChange: (oe) => T(K, oe)
                  }
                ),
                /* @__PURE__ */ g.jsx(Me, { size: "sm", loading: X === "probe:" + K.id, onClick: () => F(K), children: c("action_test") }),
                /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: () => me(K), children: c("action_delete") })
              ] })
            ] }, K.id))
          ]
        }
      )
    ] }),
    /* @__PURE__ */ g.jsx(
      At,
      {
        title: c("a2a_audit"),
        subtitle: "admin_audit_logs · zero plaintext secrets; CSV and JSON are generated on the server.",
        children: /* @__PURE__ */ g.jsxs("div", { className: "lg-card-foot", children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => Um("csv").catch((K) => u(Ke(K), "bad")), children: "Export CSV" }),
          /* @__PURE__ */ g.jsx(Me, { onClick: () => Um("json").catch((K) => u(Ke(K), "bad")), children: "Export JSON" })
        ] })
      }
    ),
    /* @__PURE__ */ g.jsx(
      aw,
      {
        open: _,
        kinds: S.length ? S : ["openai"],
        t: c,
        notify: u,
        onClose: () => j(!1),
        onSaved: () => {
          j(!1), u(c("msg_saved"), "ok"), Z().catch(() => {
          });
        }
      }
    ),
    /* @__PURE__ */ g.jsx(
      Ss,
      {
        open: J !== null,
        onOpenChange: (K) => {
          K || Y(null);
        },
        title: "Rotate bot token?",
        description: J ? `${J.id} — the old token stops working on the next request. The new plaintext is shown exactly once.` : "",
        actions: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => Y(null), children: c("action_cancel") }),
          /* @__PURE__ */ g.jsx(Me, { variant: "filled", loading: X === "rotate:" + J?.id, onClick: be, children: "Rotate" })
        ] })
      }
    ),
    /* @__PURE__ */ g.jsx(
      Ss,
      {
        open: le !== null,
        onOpenChange: (K) => {
          K || P(null);
        },
        title: "Revoke bot token?",
        description: le ? `${le.id} — the token becomes unusable immediately and cannot be restored; rotate afterwards to issue a new one.` : "",
        actions: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => P(null), children: c("action_cancel") }),
          /* @__PURE__ */ g.jsx(Me, { destructive: !0, loading: X === "revoke:" + le?.id, onClick: He, children: "Revoke" })
        ] })
      }
    ),
    /* @__PURE__ */ g.jsx(
      Ss,
      {
        open: de !== null,
        onOpenChange: (K) => {
          K || me(null);
        },
        title: "Delete provider?",
        description: de ? `${de.name} · ${de.kind}` : "",
        actions: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => me(null), children: c("action_cancel") }),
          /* @__PURE__ */ g.jsx(Me, { destructive: !0, loading: X === "delete-provider:" + de?.id, onClick: ae, children: c("action_delete") })
        ] })
      }
    ),
    /* @__PURE__ */ g.jsx(
      ri,
      {
        open: se !== null,
        onOpenChange: (K) => {
          K || ne(null);
        },
        title: "New Bot token",
        footer: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
          /* @__PURE__ */ g.jsx(Me, { onClick: () => ne(null), children: "Done" }),
          /* @__PURE__ */ g.jsx(Me, { variant: "filled", onClick: re, children: c("action_copy") })
        ] }),
        children: /* @__PURE__ */ g.jsxs("div", { className: "lg-stack", children: [
          /* @__PURE__ */ g.jsx("p", { className: "lg-warn", children: "Shown once — store it now. The ledger and audit log only keep the mask." }),
          /* @__PURE__ */ g.jsx(gl, { "aria-label": "New bot token", value: se?.token || "", readOnly: !0, onValueChange: () => {
          } }),
          /* @__PURE__ */ g.jsx("p", { className: "lg-note lg-mono", dir: "auto", children: se?.bot })
        ] })
      }
    )
  ] });
}
function aw(r) {
  const { open: o, kinds: s, t: c, notify: u, onClose: f, onSaved: m } = r, [v, h] = N.useState(""), [y, w] = N.useState("openai"), [p, x] = N.useState(""), [S, E] = N.useState(""), [R, z] = N.useState(""), [L, V] = N.useState(""), [$, O] = N.useState(!1);
  N.useEffect(() => {
    s.length && !s.includes(y) && w(s[0]);
  }, [s, y]);
  const U = async () => {
    O(!0);
    try {
      await Qe("/api/admin/providers", {
        method: "POST",
        body: {
          name: v,
          kind: y,
          base_url: p,
          model: S,
          api_key: R,
          note: L,
          enabled: !0
        }
      }), h(""), x(""), E(""), z(""), V(""), m();
    } catch (C) {
      u(Ke(C), "bad");
    } finally {
      O(!1);
    }
  };
  return /* @__PURE__ */ g.jsx(
    ri,
    {
      open: o,
      onOpenChange: (C) => {
        C || f();
      },
      title: "Add model provider",
      footer: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
        /* @__PURE__ */ g.jsx(Me, { onClick: f, children: c("action_cancel") }),
        /* @__PURE__ */ g.jsx(Me, { variant: "filled", loading: $, disabled: !v.trim(), onClick: U, children: c("action_save") })
      ] }),
      children: /* @__PURE__ */ g.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: c("field_name") }),
        /* @__PURE__ */ g.jsx(gl, { "aria-label": c("field_name"), value: v, onValueChange: h }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "Kind" }),
        /* @__PURE__ */ g.jsx(
          Na,
          {
            "aria-label": "Kind",
            items: s.map((C) => ({ value: C, label: C })),
            value: y,
            onValueChange: w
          }
        ),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "Base URL" }),
        /* @__PURE__ */ g.jsx(gl, { "aria-label": "Base URL", value: p, onValueChange: x, placeholder: "https://…" }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "Model" }),
        /* @__PURE__ */ g.jsx(gl, { "aria-label": "Model", value: S, onValueChange: E }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "API key" }),
        /* @__PURE__ */ g.jsx(gl, { "aria-label": "API key", type: "password", value: R, onValueChange: z }),
        /* @__PURE__ */ g.jsx("div", { className: "lg-field-label", children: "Note" }),
        /* @__PURE__ */ g.jsx(gl, { "aria-label": "Note", value: L, onValueChange: V })
      ] })
    }
  );
}
function nw(r) {
  const { overview: o, status: s, t: c } = r, u = o ? !!o.loopback_only : !0, f = Number(o?.bots?.total ?? 0), m = Number(o?.running ?? 0), v = Number(o?.messages?.incoming ?? 0) + Number(o?.messages?.outgoing ?? 0), h = !!o?.cli_present, y = o && s ? [
    { label: "API", tone: "ok" },
    { label: `${o.host}:${o.port}`, tone: u ? "ok" : "bad", mono: !0 },
    { label: u ? "Loopback only" : "LAN exposed", tone: u ? "ok" : "bad" },
    { label: `v${o.version || "?"}`, mono: !0 },
    { label: `schema v${s?.schema_version ?? "?"}`, mono: !0 },
    { label: `${m}/${f} ${c("dash_running")}`, tone: m > 0 ? "ok" : void 0 },
    { label: `${zl(v)} messages` },
    { label: h ? "popopx-cli ready" : "popopx-cli missing", tone: h ? "ok" : "warn" }
  ] : [{ label: "Connecting…", tone: "warn" }];
  return /* @__PURE__ */ g.jsx(gf, { className: "lg-capsule", style: { borderRadius: 999 }, children: y.map((w, p) => /* @__PURE__ */ g.jsxs("span", { className: "lg-cap-item", children: [
    p > 0 && /* @__PURE__ */ g.jsx("span", { className: "lg-cap-divider", "aria-hidden": "true" }),
    /* @__PURE__ */ g.jsx(F2, { tone: w.tone }),
    w.mono ? /* @__PURE__ */ g.jsx("span", { className: "lg-mono", dir: "auto", children: w.label }) : /* @__PURE__ */ g.jsx("span", { children: w.label })
  ] }, p)) });
}
function iw(r) {
  const { open: o, canClose: s = !1, onClose: c, onDone: u, t: f } = r, [m, v] = N.useState(""), [h, y] = N.useState(""), [w, p] = N.useState(!1), x = async () => {
    const S = m.trim();
    if (!S) {
      y(f("msg_unauthorized"));
      return;
    }
    p(!0), y("");
    try {
      await Z2(S), v(""), u();
    } catch (E) {
      y(Ke(E));
    } finally {
      p(!1);
    }
  };
  return /* @__PURE__ */ g.jsx(
    ri,
    {
      open: o,
      dismissible: s,
      closeButton: s,
      onOpenChange: (S) => {
        !S && s && c?.();
      },
      size: "sm",
      title: f("field_token"),
      footer: /* @__PURE__ */ g.jsxs(g.Fragment, { children: [
        s && /* @__PURE__ */ g.jsx(Me, { onClick: c, children: f("action_cancel") }),
        /* @__PURE__ */ g.jsx(Me, { variant: "filled", loading: w, onClick: x, children: f("action_save") })
      ] }),
      children: /* @__PURE__ */ g.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ g.jsx("p", { className: "lg-note", children: f("msg_unauthorized") }),
        /* @__PURE__ */ g.jsx(
          gl,
          {
            "aria-label": f("field_token"),
            type: "password",
            value: m,
            onValueChange: v,
            placeholder: "X-Studio-Token"
          }
        ),
        h && /* @__PURE__ */ g.jsx("p", { className: "lg-error", children: h })
      ] })
    }
  );
}
const rw = {
  fallback: "en",
  locales: ["en"],
  rtl: ["ar"],
  labels: { en: "English" },
  admin: { en: {} }
};
let ps = null;
function Mr() {
  if (ps) return ps;
  const r = document.getElementById("i18n-catalog");
  let o = null;
  try {
    o = r ? JSON.parse(r.textContent || "{}") : null;
  } catch {
    o = null;
  }
  return ps = o && o.admin && o.locales ? o : rw, ps;
}
const Ud = {
  zh: "zh-Hans",
  "zh-cn": "zh-Hans",
  "zh-sg": "zh-Hans",
  "zh-hans": "zh-Hans",
  "zh-hans-cn": "zh-Hans",
  "zh-tw": "zh-Hant",
  "zh-hk": "zh-Hant",
  "zh-mo": "zh-Hant",
  "zh-hant": "zh-Hant",
  "zh-hant-tw": "zh-Hant",
  "zh-hant-hk": "zh-Hant",
  pt: "pt-BR"
};
function tf(r) {
  const o = Mr(), s = {};
  for (const f of o.locales) s[f.toLowerCase()] = f;
  const c = String(r || "").trim().replace(/_/g, "-").toLowerCase();
  if (!c) return "";
  if (s[c]) return s[c];
  if (Ud[c]) return Ud[c];
  const u = c.split("-")[0];
  return Ud[u] || s[u] || "";
}
function ow() {
  const r = tf(localStorage.getItem("popopx.locale") || "");
  if (r) return r;
  const o = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"];
  for (const s of o) {
    const c = tf(s);
    if (c) return c;
  }
  return Mr().fallback || "en";
}
function sw(r) {
  const o = Mr(), s = o.admin[r] || {}, c = o.admin[o.fallback] || {};
  return (u, f) => s[u] || c[u] || f || u;
}
function Hm(r) {
  return Mr().rtl.includes(r);
}
function cw() {
  const [r, o] = N.useState(ow), s = N.useMemo(() => sw(r), [r]), [c, u] = N.useState("overview"), [f, m] = N.useState("checking"), [v, h] = N.useState(null), [y, w] = N.useState(null), [p, x] = N.useState(null), [S, E] = N.useState({}), [R, z] = N.useState(null), L = N.useRef(void 0), V = N.useCallback((Y, le = "ok") => {
    z({ text: Y, tone: le }), L.current && window.clearTimeout(L.current), L.current = window.setTimeout(() => z(null), 4200);
  }, []);
  N.useEffect(() => {
    document.documentElement.lang = r, document.documentElement.dir = Hm(r) ? "rtl" : "ltr";
  }, [r]), N.useEffect(() => {
    let Y = !1;
    return J2().then((le) => {
      Y || m(le ? "yes" : "no");
    }), () => {
      Y = !0;
    };
  }, []), N.useEffect(() => {
    const Y = () => m("no");
    return window.addEventListener("lg-console-unauthorized", Y), () => window.removeEventListener("lg-console-unauthorized", Y);
  }, []), N.useEffect(() => {
    const Y = (le) => {
      if (le.key !== "popopx.locale") return;
      const P = tf(le.newValue || "");
      P && o(P);
    };
    return window.addEventListener("storage", Y), () => window.removeEventListener("storage", Y);
  }, []), N.useEffect(() => () => {
    L.current && window.clearTimeout(L.current);
  }, []);
  const $ = N.useCallback(async () => {
    if (f === "yes")
      try {
        const [Y, le, P] = await Promise.all([
          Qe("/api/admin/overview"),
          Qe("/api/admin/status"),
          Qe("/api/admin/bots")
        ]);
        h(Y), w(le), x(P);
      } catch (Y) {
        if (Y instanceof Tr && Y.status === 401) return;
        V(Ke(Y), "bad");
      }
  }, [f, V]);
  N.useEffect(() => {
    if (f !== "yes") return;
    $();
    const Y = window.setInterval($, 8e3);
    return () => window.clearInterval(Y);
  }, [f, $]);
  const O = N.useMemo(
    () => Array.isArray(p?.bots) ? p.bots : [],
    [p]
  ), U = O.map((Y) => String(Y.id)).join(",");
  N.useEffect(() => {
    if (f !== "yes" || !U) return;
    let Y = !1;
    const le = U.split(",");
    return Promise.all(
      le.map(async (P) => {
        try {
          const de = await Qe(`/api/admin/bots/${encodeURIComponent(P)}/scope`);
          return [P, de];
        } catch {
          return [P, null];
        }
      })
    ).then((P) => {
      if (Y) return;
      const de = {};
      for (const [me, se] of P) se && (de[me] = se);
      E(de);
    }).catch(() => {
    }), () => {
      Y = !0;
    };
  }, [f, U]);
  const C = (Y) => {
    o(Y), localStorage.setItem("popopx.locale", Y);
  }, _ = N.useCallback(async () => {
    await K2(), h(null), w(null), x(null), E({}), m("no");
  }, []), j = N.useMemo(() => {
    const Y = Mr();
    return Y.locales.map((le) => ({
      value: le,
      label: Y.labels[le] || le
    }));
  }, []), J = () => {
    $();
  };
  return /* @__PURE__ */ g.jsxs("div", { className: "lg-app", "data-theme": "dark", dir: Hm(r) ? "rtl" : "ltr", children: [
    /* @__PURE__ */ g.jsx(q2, {}),
    /* @__PURE__ */ g.jsxs("div", { className: "lg-stage", children: [
      /* @__PURE__ */ g.jsx("div", { className: "lg-toolbar-wrap", children: /* @__PURE__ */ g.jsx(
        k2,
        {
          "aria-label": s("app_title"),
          items: [
            [{ label: s("action_refresh"), onSelect: J }],
            /* @__PURE__ */ g.jsx(H2, { title: s("app_title"), subtitle: s("app_tagline") }, "title"),
            "spacer",
            /* @__PURE__ */ g.jsx(
              j2,
              {
                "aria-label": "Console view",
                items: [
                  { value: "overview", label: s("nav_dashboard") },
                  { value: "orchestration", label: s("nav_orch") },
                  { value: "security", label: s("nav_security", "Security") }
                ],
                value: c,
                onValueChange: (Y) => u(Y)
              },
              "nav"
            ),
            [{ label: "Classic console", onSelect: () => window.location.assign("?classic=1") }]
          ]
        }
      ) }),
      /* @__PURE__ */ g.jsxs("div", { className: "lg-capsulebar", children: [
        /* @__PURE__ */ g.jsx(nw, { overview: v, status: y, t: s }),
        /* @__PURE__ */ g.jsx("span", { className: "lg-spacer" }),
        /* @__PURE__ */ g.jsx(
          Na,
          {
            "aria-label": s("language"),
            items: j,
            value: r,
            onValueChange: C
          }
        ),
        f === "yes" && /* @__PURE__ */ g.jsx(Me, { size: "sm", onClick: _, children: s("action_logout", "Sign out") })
      ] }),
      /* @__PURE__ */ g.jsxs("div", { className: "lg-body", children: [
        c === "overview" && /* @__PURE__ */ g.jsx(
          tw,
          {
            overview: v,
            botsData: p,
            scopes: S,
            t: s,
            reload: $,
            notify: V
          }
        ),
        c === "orchestration" && /* @__PURE__ */ g.jsx(I2, { bots: O, t: s, notify: V }),
        c === "security" && /* @__PURE__ */ g.jsx(lw, { bots: O, status: y, t: s, notify: V })
      ] })
    ] }),
    /* @__PURE__ */ g.jsx(
      iw,
      {
        open: f === "no",
        canClose: !1,
        onDone: () => m("yes"),
        t: s
      }
    ),
    R && /* @__PURE__ */ g.jsx(gf, { className: "lg-toast" + (R.tone === "bad" ? " bad" : ""), style: { borderRadius: 999 }, children: /* @__PURE__ */ g.jsx("span", { children: R.text }) })
  ] });
}
$2();
if (window.__LG_CONSOLE__) {
  const r = document.createElement("style");
  r.id = "lg-console-style", r.textContent = xx, document.head.appendChild(r);
  const o = document.createElement("div");
  o.id = "lg-console-root", document.body.appendChild(o), yx.createRoot(o).render(
    /* @__PURE__ */ g.jsx(N.StrictMode, { children: /* @__PURE__ */ g.jsx(cw, {}) })
  ), window.__LG_MOUNTED__ = !0;
}
