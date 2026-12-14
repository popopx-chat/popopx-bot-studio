var uy = Object.defineProperty;
var dy = (r, s, o) => s in r ? uy(r, s, { enumerable: !0, configurable: !0, writable: !0, value: o }) : r[s] = o;
var k0 = (r, s, o) => dy(r, typeof s != "symbol" ? s + "" : s, o);
var pd = { exports: {} }, nr = {};
var B0;
function fy() {
  if (B0) return nr;
  B0 = 1;
  var r = /* @__PURE__ */ Symbol.for("react.transitional.element"), s = /* @__PURE__ */ Symbol.for("react.fragment");
  function o(c, u, g) {
    var h = null;
    if (g !== void 0 && (h = "" + g), u.key !== void 0 && (h = "" + u.key), "key" in u) {
      g = {};
      for (var v in u)
        v !== "key" && (g[v] = u[v]);
    } else g = u;
    return u = g.ref, {
      $$typeof: r,
      type: c,
      key: h,
      ref: u !== void 0 ? u : null,
      props: g
    };
  }
  return nr.Fragment = s, nr.jsx = o, nr.jsxs = o, nr;
}
var q0;
function gy() {
  return q0 || (q0 = 1, pd.exports = fy()), pd.exports;
}
var d = gy(), md = { exports: {} }, _e = {};
var G0;
function hy() {
  if (G0) return _e;
  G0 = 1;
  var r = /* @__PURE__ */ Symbol.for("react.transitional.element"), s = /* @__PURE__ */ Symbol.for("react.portal"), o = /* @__PURE__ */ Symbol.for("react.fragment"), c = /* @__PURE__ */ Symbol.for("react.strict_mode"), u = /* @__PURE__ */ Symbol.for("react.profiler"), g = /* @__PURE__ */ Symbol.for("react.consumer"), h = /* @__PURE__ */ Symbol.for("react.context"), v = /* @__PURE__ */ Symbol.for("react.forward_ref"), m = /* @__PURE__ */ Symbol.for("react.suspense"), b = /* @__PURE__ */ Symbol.for("react.memo"), y = /* @__PURE__ */ Symbol.for("react.lazy"), p = /* @__PURE__ */ Symbol.for("react.activity"), w = /* @__PURE__ */ Symbol.for("react.view_transition"), S = Symbol.iterator;
  function E(M) {
    return M === null || typeof M != "object" ? null : (M = S && M[S] || M["@@iterator"], typeof M == "function" ? M : null);
  }
  var j = {
    isMounted: function() {
      return !1;
    },
    enqueueForceUpdate: function() {
    },
    enqueueReplaceState: function() {
    },
    enqueueSetState: function() {
    }
  }, N = Object.assign, D = {};
  function k(M, W, ne) {
    this.props = M, this.context = W, this.refs = D, this.updater = ne || j;
  }
  k.prototype.isReactComponent = {}, k.prototype.setState = function(M, W) {
    if (typeof M != "object" && typeof M != "function" && M != null)
      throw Error(
        "takes an object of state variables to update or a function which returns an object of state variables."
      );
    this.updater.enqueueSetState(this, M, W, "setState");
  }, k.prototype.forceUpdate = function(M) {
    this.updater.enqueueForceUpdate(this, M, "forceUpdate");
  };
  function G() {
  }
  G.prototype = k.prototype;
  function R(M, W, ne) {
    this.props = M, this.context = W, this.refs = D, this.updater = ne || j;
  }
  var H = R.prototype = new G();
  H.constructor = R, N(H, k.prototype), H.isPureReactComponent = !0;
  var A = Array.isArray;
  function _() {
  }
  var O = { H: null, A: null, T: null, S: null }, K = Object.prototype.hasOwnProperty;
  function F(M, W, ne) {
    var oe = ne.ref;
    return {
      $$typeof: r,
      type: M,
      key: W,
      ref: oe !== void 0 ? oe : null,
      props: ne
    };
  }
  function ie(M, W) {
    return F(M.type, W, M.props);
  }
  function J(M) {
    return typeof M == "object" && M !== null && M.$$typeof === r;
  }
  function ue(M) {
    var W = { "=": "=0", ":": "=2" };
    return "$" + M.replace(/[=:]/g, function(ne) {
      return W[ne];
    });
  }
  var me = /\/+/g;
  function le(M, W) {
    return typeof M == "object" && M !== null && M.key != null ? ue("" + M.key) : W.toString(36);
  }
  function I(M) {
    switch (M.status) {
      case "fulfilled":
        return M.value;
      case "rejected":
        throw M.reason;
      default:
        switch (typeof M.status == "string" ? M.then(_, _) : (M.status = "pending", M.then(
          function(W) {
            M.status === "pending" && (M.status = "fulfilled", M.value = W);
          },
          function(W) {
            M.status === "pending" && (M.status = "rejected", M.reason = W);
          }
        )), M.status) {
          case "fulfilled":
            return M.value;
          case "rejected":
            throw M.reason;
        }
    }
    throw M;
  }
  function Y(M, W, ne, oe, he) {
    var Z = typeof M;
    (Z === "undefined" || Z === "boolean") && (M = null);
    var se = !1;
    if (M === null) se = !0;
    else
      switch (Z) {
        case "bigint":
        case "string":
        case "number":
          se = !0;
          break;
        case "object":
          switch (M.$$typeof) {
            case r:
            case s:
              se = !0;
              break;
            case y:
              return se = M._init, Y(
                se(M._payload),
                W,
                ne,
                oe,
                he
              );
          }
      }
    if (se)
      return he = he(M), se = oe === "" ? "." + le(M, 0) : oe, A(he) ? (ne = "", se != null && (ne = se.replace(me, "$&/") + "/"), Y(he, W, ne, "", function(Se) {
        return Se;
      })) : he != null && (J(he) && (he = ie(
        he,
        ne + (he.key == null || M && M.key === he.key ? "" : ("" + he.key).replace(
          me,
          "$&/"
        ) + "/") + se
      )), W.push(he)), 1;
    se = 0;
    var P = oe === "" ? "." : oe + ":";
    if (A(M))
      for (var ce = 0; ce < M.length; ce++)
        oe = M[ce], Z = P + le(oe, ce), se += Y(
          oe,
          W,
          ne,
          Z,
          he
        );
    else if (ce = E(M), typeof ce == "function")
      for (M = ce.call(M), ce = 0; !(oe = M.next()).done; )
        oe = oe.value, Z = P + le(oe, ce++), se += Y(
          oe,
          W,
          ne,
          Z,
          he
        );
    else if (Z === "object") {
      if (typeof M.then == "function")
        return Y(
          I(M),
          W,
          ne,
          oe,
          he
        );
      throw W = String(M), Error(
        "Objects are not valid as a React child (found: " + (W === "[object Object]" ? "object with keys {" + Object.keys(M).join(", ") + "}" : W) + "). If you meant to render a collection of children, use an array instead."
      );
    }
    return se;
  }
  function re(M, W, ne) {
    if (M == null) return M;
    var oe = [], he = 0;
    return Y(M, oe, "", "", function(Z) {
      return W.call(ne, Z, he++);
    }), oe;
  }
  function V(M) {
    if (M._status === -1) {
      var W = M._result, ne = W();
      ne.then(
        function(oe) {
          (M._status === 0 || M._status === -1) && (M._status = 1, M._result = oe, ne.status === void 0 && (ne.status = "fulfilled", ne.value = oe));
        },
        function(oe) {
          (M._status === 0 || M._status === -1) && (M._status = 2, M._result = oe, ne.status === void 0 && (ne.status = "rejected", ne.reason = oe));
        }
      ), M._status === -1 && (M._status = 0, M._result = ne);
    }
    if (M._status === 1) return M._result.default;
    throw M._result;
  }
  var ge = typeof reportError == "function" ? reportError : function(M) {
    if (typeof window == "object" && typeof window.ErrorEvent == "function") {
      var W = new window.ErrorEvent("error", {
        bubbles: !0,
        cancelable: !0,
        message: typeof M == "object" && M !== null && typeof M.message == "string" ? String(M.message) : String(M),
        error: M
      });
      if (!window.dispatchEvent(W)) return;
    } else if (typeof process == "object" && typeof process.emit == "function") {
      process.emit("uncaughtException", M);
      return;
    }
    console.error(M);
  };
  function Te(M) {
    var W = O.T, ne = {};
    ne.types = W !== null ? W.types : null, O.T = ne;
    try {
      var oe = M(), he = O.S;
      he !== null && he(ne, oe), typeof oe == "object" && oe !== null && typeof oe.then == "function" && oe.then(_, ge);
    } catch (Z) {
      ge(Z);
    } finally {
      W !== null && ne.types !== null && (W.types = ne.types), O.T = W;
    }
  }
  function xe(M) {
    var W = O.T;
    if (W !== null) {
      var ne = W.types;
      ne === null ? W.types = [M] : ne.indexOf(M) === -1 && ne.push(M);
    } else Te(xe.bind(null, M));
  }
  var He = {
    map: re,
    forEach: function(M, W, ne) {
      re(
        M,
        function() {
          W.apply(this, arguments);
        },
        ne
      );
    },
    count: function(M) {
      var W = 0;
      return re(M, function() {
        W++;
      }), W;
    },
    toArray: function(M) {
      return re(M, function(W) {
        return W;
      }) || [];
    },
    only: function(M) {
      if (!J(M))
        throw Error(
          "React.Children.only expected to receive a single React element child."
        );
      return M;
    }
  };
  return _e.Activity = p, _e.Children = He, _e.Component = k, _e.Fragment = o, _e.Profiler = u, _e.PureComponent = R, _e.StrictMode = c, _e.Suspense = m, _e.ViewTransition = w, _e.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE = O, _e.__COMPILER_RUNTIME = {
    __proto__: null,
    c: function(M) {
      return O.H.useMemoCache(M);
    }
  }, _e.addTransitionType = xe, _e.cache = function(M) {
    return function() {
      return M.apply(null, arguments);
    };
  }, _e.cacheSignal = function() {
    return null;
  }, _e.cloneElement = function(M, W, ne) {
    if (M == null)
      throw Error(
        "The argument must be a React element, but you passed " + M + "."
      );
    var oe = N({}, M.props), he = M.key;
    if (W != null)
      for (Z in W.key !== void 0 && (he = "" + W.key), W)
        !K.call(W, Z) || Z === "key" || Z === "__self" || Z === "__source" || Z === "ref" && W.ref === void 0 || (oe[Z] = W[Z]);
    var Z = arguments.length - 2;
    if (Z === 1) oe.children = ne;
    else if (1 < Z) {
      for (var se = Array(Z), P = 0; P < Z; P++)
        se[P] = arguments[P + 2];
      oe.children = se;
    }
    return F(M.type, he, oe);
  }, _e.createContext = function(M) {
    return M = {
      $$typeof: h,
      _currentValue: M,
      _currentValue2: M,
      _threadCount: 0,
      Provider: null,
      Consumer: null
    }, M.Provider = M, M.Consumer = {
      $$typeof: g,
      _context: M
    }, M;
  }, _e.createElement = function(M, W, ne) {
    var oe, he = {}, Z = null;
    if (W != null)
      for (oe in W.key !== void 0 && (Z = "" + W.key), W)
        K.call(W, oe) && oe !== "key" && oe !== "__self" && oe !== "__source" && (he[oe] = W[oe]);
    var se = arguments.length - 2;
    if (se === 1) he.children = ne;
    else if (1 < se) {
      for (var P = Array(se), ce = 0; ce < se; ce++)
        P[ce] = arguments[ce + 2];
      he.children = P;
    }
    if (M && M.defaultProps)
      for (oe in se = M.defaultProps, se)
        he[oe] === void 0 && (he[oe] = se[oe]);
    return F(M, Z, he);
  }, _e.createRef = function() {
    return { current: null };
  }, _e.forwardRef = function(M) {
    return { $$typeof: v, render: M };
  }, _e.isValidElement = J, _e.lazy = function(M) {
    return {
      $$typeof: y,
      _payload: { _status: -1, _result: M },
      _init: V
    };
  }, _e.memo = function(M, W) {
    return {
      $$typeof: b,
      type: M,
      compare: W === void 0 ? null : W
    };
  }, _e.startTransition = Te, _e.unstable_useCacheRefresh = function() {
    return O.H.useCacheRefresh();
  }, _e.use = function(M) {
    return O.H.use(M);
  }, _e.useActionState = function(M, W, ne) {
    return O.H.useActionState(M, W, ne);
  }, _e.useCallback = function(M, W) {
    return O.H.useCallback(M, W);
  }, _e.useContext = function(M) {
    return O.H.useContext(M);
  }, _e.useDebugValue = function() {
  }, _e.useDeferredValue = function(M, W) {
    return O.H.useDeferredValue(M, W);
  }, _e.useEffect = function(M, W) {
    return O.H.useEffect(M, W);
  }, _e.useEffectEvent = function(M) {
    return O.H.useEffectEvent(M);
  }, _e.useId = function() {
    return O.H.useId();
  }, _e.useImperativeHandle = function(M, W, ne) {
    return O.H.useImperativeHandle(M, W, ne);
  }, _e.useInsertionEffect = function(M, W) {
    return O.H.useInsertionEffect(M, W);
  }, _e.useLayoutEffect = function(M, W) {
    return O.H.useLayoutEffect(M, W);
  }, _e.useMemo = function(M, W) {
    return O.H.useMemo(M, W);
  }, _e.useOptimistic = function(M, W) {
    return O.H.useOptimistic(M, W);
  }, _e.useReducer = function(M, W, ne) {
    return O.H.useReducer(M, W, ne);
  }, _e.useRef = function(M) {
    return O.H.useRef(M);
  }, _e.useState = function(M) {
    return O.H.useState(M);
  }, _e.useSyncExternalStore = function(M, W, ne) {
    return O.H.useSyncExternalStore(
      M,
      W,
      ne
    );
  }, _e.useTransition = function() {
    return O.H.useTransition();
  }, _e.version = "19.3.1", _e;
}
var Y0;
function af() {
  return Y0 || (Y0 = 1, md.exports = hy()), md.exports;
}
var T = af(), vd = { exports: {} }, ir = {}, bd = { exports: {} }, xd = {};
var X0;
function py() {
  return X0 || (X0 = 1, (function(r) {
    function s(I, Y) {
      var re = I.length;
      I.push(Y);
      e: for (; 0 < re; ) {
        var V = re - 1 >>> 1, ge = I[V];
        if (0 < u(ge, Y))
          I[V] = Y, I[re] = ge, re = V;
        else break e;
      }
    }
    function o(I) {
      return I.length === 0 ? null : I[0];
    }
    function c(I) {
      if (I.length === 0) return null;
      var Y = I[0], re = I.pop();
      if (re !== Y) {
        I[0] = re;
        e: for (var V = 0, ge = I.length, Te = ge >>> 1; V < Te; ) {
          var xe = 2 * (V + 1) - 1, He = I[xe], M = xe + 1, W = I[M];
          if (0 > u(He, re))
            M < ge && 0 > u(W, He) ? (I[V] = W, I[M] = re, V = M) : (I[V] = He, I[xe] = re, V = xe);
          else if (M < ge && 0 > u(W, re))
            I[V] = W, I[M] = re, V = M;
          else break e;
        }
      }
      return Y;
    }
    function u(I, Y) {
      var re = I.sortIndex - Y.sortIndex;
      return re !== 0 ? re : I.id - Y.id;
    }
    if (r.unstable_now = void 0, typeof performance == "object" && typeof performance.now == "function") {
      var g = performance;
      r.unstable_now = function() {
        return g.now();
      };
    } else {
      var h = Date, v = h.now();
      r.unstable_now = function() {
        return h.now() - v;
      };
    }
    var m = [], b = [], y = 1, p = null, w = 3, S = !1, E = !1, j = !1, N = !1, D = typeof setTimeout == "function" ? setTimeout : null, k = typeof clearTimeout == "function" ? clearTimeout : null, G = typeof setImmediate < "u" ? setImmediate : null;
    function R(I) {
      for (var Y = o(b); Y !== null; ) {
        if (Y.callback === null) c(b);
        else if (Y.startTime <= I)
          c(b), Y.sortIndex = Y.expirationTime, s(m, Y);
        else break;
        Y = o(b);
      }
    }
    function H(I) {
      if (j = !1, R(I), !E)
        if (o(m) !== null)
          E = !0, A || (A = !0, J());
        else {
          var Y = o(b);
          Y !== null && le(H, Y.startTime - I);
        }
    }
    var A = !1, _ = -1, O = 5, K = -1;
    function F() {
      return N ? !0 : !(r.unstable_now() - K < O);
    }
    function ie() {
      if (N = !1, A) {
        var I = r.unstable_now();
        K = I;
        var Y = !0;
        try {
          e: {
            E = !1, j && (j = !1, k(_), _ = -1), S = !0;
            var re = w;
            try {
              t: {
                for (R(I), p = o(m); p !== null && !(p.expirationTime > I && F()); ) {
                  var V = p.callback;
                  if (typeof V == "function") {
                    p.callback = null, w = p.priorityLevel;
                    var ge = V(
                      p.expirationTime <= I
                    );
                    if (I = r.unstable_now(), typeof ge == "function") {
                      p.callback = ge, R(I), Y = !0;
                      break t;
                    }
                    p === o(m) && c(m), R(I);
                  } else c(m);
                  p = o(m);
                }
                if (p !== null) Y = !0;
                else {
                  var Te = o(b);
                  Te !== null && le(
                    H,
                    Te.startTime - I
                  ), Y = !1;
                }
              }
              break e;
            } finally {
              p = null, w = re, S = !1;
            }
            Y = void 0;
          }
        } finally {
          Y ? J() : A = !1;
        }
      }
    }
    var J;
    if (typeof G == "function")
      J = function() {
        G(ie);
      };
    else if (typeof MessageChannel < "u") {
      var ue = new MessageChannel(), me = ue.port2;
      ue.port1.onmessage = ie, J = function() {
        me.postMessage(null);
      };
    } else
      J = function() {
        D(ie, 0);
      };
    function le(I, Y) {
      _ = D(function() {
        I(r.unstable_now());
      }, Y);
    }
    r.unstable_IdlePriority = 5, r.unstable_ImmediatePriority = 1, r.unstable_LowPriority = 4, r.unstable_NormalPriority = 3, r.unstable_Profiling = null, r.unstable_UserBlockingPriority = 2, r.unstable_cancelCallback = function(I) {
      I.callback = null;
    }, r.unstable_forceFrameRate = function(I) {
      0 > I || 125 < I ? console.error(
        "forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported"
      ) : O = 0 < I ? Math.floor(1e3 / I) : 5;
    }, r.unstable_getCurrentPriorityLevel = function() {
      return w;
    }, r.unstable_next = function(I) {
      switch (w) {
        case 1:
        case 2:
        case 3:
          var Y = 3;
          break;
        default:
          Y = w;
      }
      var re = w;
      w = Y;
      try {
        return I();
      } finally {
        w = re;
      }
    }, r.unstable_requestPaint = function() {
      N = !0;
    }, r.unstable_runWithPriority = function(I, Y) {
      switch (I) {
        case 1:
        case 2:
        case 3:
        case 4:
        case 5:
          break;
        default:
          I = 3;
      }
      var re = w;
      w = I;
      try {
        return Y();
      } finally {
        w = re;
      }
    }, r.unstable_scheduleCallback = function(I, Y, re) {
      var V = r.unstable_now();
      switch (typeof re == "object" && re !== null ? (re = re.delay, re = typeof re == "number" && 0 < re ? V + re : V) : re = V, I) {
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
      return ge = re + ge, I = {
        id: y++,
        callback: Y,
        priorityLevel: I,
        startTime: re,
        expirationTime: ge,
        sortIndex: -1
      }, re > V ? (I.sortIndex = re, s(b, I), o(m) === null && I === o(b) && (j ? (k(_), _ = -1) : j = !0, le(H, re - V))) : (I.sortIndex = ge, s(m, I), E || S || (E = !0, A || (A = !0, J()))), I;
    }, r.unstable_shouldYield = F, r.unstable_wrapCallback = function(I) {
      var Y = w;
      return function() {
        var re = w;
        w = Y;
        try {
          return I.apply(this, arguments);
        } finally {
          w = re;
        }
      };
    };
  })(xd)), xd;
}
var $0;
function my() {
  return $0 || ($0 = 1, bd.exports = py()), bd.exports;
}
var yd = { exports: {} }, Tt = {};
var V0;
function vy() {
  if (V0) return Tt;
  V0 = 1;
  var r = af();
  function s(y) {
    var p = "https://react.dev/errors/" + y;
    if (1 < arguments.length) {
      p += "?args[]=" + encodeURIComponent(arguments[1]);
      for (var w = 2; w < arguments.length; w++)
        p += "&args[]=" + encodeURIComponent(arguments[w]);
    }
    return "Minified React error #" + y + "; visit " + p + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
  }
  function o() {
  }
  var c = {
    d: {
      f: o,
      r: function() {
        throw Error(s(522));
      },
      D: o,
      C: o,
      L: o,
      m: o,
      X: o,
      S: o,
      M: o
    },
    p: 0,
    findDOMNode: null
  }, u = /* @__PURE__ */ Symbol.for("react.portal"), g = /* @__PURE__ */ Symbol.for("react.recoverable"), h = /* @__PURE__ */ Symbol.for("react.optimistic_key");
  function v(y, p, w) {
    var S = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
    return {
      $$typeof: u,
      key: S == null ? null : S === h ? h : "" + S,
      children: y,
      containerInfo: p,
      implementation: w
    };
  }
  var m = r.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE;
  function b(y, p) {
    if (y === "font") return "";
    if (typeof p == "string")
      return p === "use-credentials" ? p : "";
  }
  return Tt.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE = c, Tt.browser = function(y) {
    return { $$typeof: g, _reason: y };
  }, Tt.createPortal = function(y, p) {
    var w = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
    if (!p || p.nodeType !== 1 && p.nodeType !== 9 && p.nodeType !== 11)
      throw Error(s(299));
    return v(y, p, null, w);
  }, Tt.flushSync = function(y) {
    var p = m.T, w = c.p;
    try {
      if (m.T = null, c.p = 2, y) return y();
    } finally {
      m.T = p, c.p = w, c.d.f();
    }
  }, Tt.preconnect = function(y, p) {
    typeof y == "string" && (p ? (p = p.crossOrigin, p = typeof p == "string" ? p === "use-credentials" ? p : "" : void 0) : p = null, c.d.C(y, p));
  }, Tt.prefetchDNS = function(y) {
    typeof y == "string" && c.d.D(y);
  }, Tt.preinit = function(y, p) {
    if (typeof y == "string" && p && typeof p.as == "string") {
      var w = p.as, S = b(w, p.crossOrigin), E = typeof p.integrity == "string" ? p.integrity : void 0, j = typeof p.fetchPriority == "string" ? p.fetchPriority : void 0;
      w === "style" ? c.d.S(
        y,
        typeof p.precedence == "string" ? p.precedence : void 0,
        {
          crossOrigin: S,
          integrity: E,
          fetchPriority: j
        }
      ) : w === "script" && c.d.X(y, {
        crossOrigin: S,
        integrity: E,
        fetchPriority: j,
        nonce: typeof p.nonce == "string" ? p.nonce : void 0
      });
    }
  }, Tt.preinitModule = function(y, p) {
    if (typeof y == "string")
      if (typeof p == "object" && p !== null) {
        if (p.as == null || p.as === "script") {
          var w = b(
            p.as,
            p.crossOrigin
          );
          c.d.M(y, {
            crossOrigin: w,
            integrity: typeof p.integrity == "string" ? p.integrity : void 0,
            nonce: typeof p.nonce == "string" ? p.nonce : void 0,
            fetchPriority: typeof p.fetchPriority == "string" ? p.fetchPriority : void 0
          });
        }
      } else p == null && c.d.M(y);
  }, Tt.preload = function(y, p) {
    if (typeof y == "string" && typeof p == "object" && p !== null && typeof p.as == "string") {
      var w = p.as, S = b(w, p.crossOrigin);
      c.d.L(y, w, {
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
  }, Tt.preloadModule = function(y, p) {
    if (typeof y == "string")
      if (p) {
        var w = b(p.as, p.crossOrigin);
        c.d.m(y, {
          as: typeof p.as == "string" && p.as !== "script" ? p.as : void 0,
          crossOrigin: w,
          integrity: typeof p.integrity == "string" ? p.integrity : void 0,
          nonce: typeof p.nonce == "string" ? p.nonce : void 0,
          fetchPriority: typeof p.fetchPriority == "string" ? p.fetchPriority : void 0
        });
      } else c.d.m(y);
  }, Tt.requestFormReset = function(y) {
    c.d.r(y);
  }, Tt.unstable_batchedUpdates = function(y, p) {
    return y(p);
  }, Tt.useFormState = function(y, p, w) {
    return m.H.useFormState(y, p, w);
  }, Tt.useFormStatus = function() {
    return m.H.useHostTransitionStatus();
  }, Tt.version = "19.3.1", Tt;
}
var Q0;
function Lm() {
  if (Q0) return yd.exports;
  Q0 = 1;
  function r() {
    if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(r);
      } catch (s) {
        console.error(s);
      }
  }
  return r(), yd.exports = vy(), yd.exports;
}
var Z0;
function by() {
  if (Z0) return ir;
  Z0 = 1;
  var r = my(), s = af(), o = Lm();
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
  function g(e) {
    for (var t = e, l = t; l && !l.alternate; )
      t = l, (t.flags & 4098) !== 0 && (e = t.return), l = t.return;
    for (; t.return; ) t = t.return;
    return t.tag === 3 ? e : null;
  }
  function h(e) {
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
  function m(e) {
    if (g(e) !== e)
      throw Error(c(188));
  }
  function b(e) {
    var t = e.alternate;
    if (!t) {
      if (t = g(e), t === null) throw Error(c(188));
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
          if (i === l) return m(n), e;
          if (i === a) return m(n), t;
          i = i.sibling;
        }
        throw Error(c(188));
      }
      if (l.return !== a.return) l = n, a = i;
      else {
        for (var f = !1, x = n.child; x; ) {
          if (x === l) {
            f = !0, l = n, a = i;
            break;
          }
          if (x === a) {
            f = !0, a = n, l = i;
            break;
          }
          x = x.sibling;
        }
        if (!f) {
          for (x = i.child; x; ) {
            if (x === l) {
              f = !0, l = i, a = n;
              break;
            }
            if (x === a) {
              f = !0, a = i, l = n;
              break;
            }
            x = x.sibling;
          }
          if (!f) throw Error(c(189));
        }
      }
      if (l.alternate !== a) throw Error(c(190));
    }
    if (l.tag !== 3) throw Error(c(188));
    return l.stateNode.current === l ? e : t;
  }
  function y(e) {
    var t = e.tag;
    if (t === 5 || t === 26 || t === 27 || t === 6) return e;
    for (e = e.child; e !== null; ) {
      if (t = y(e), t !== null) return t;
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
  function w(e) {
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
    var t = [null, null], l = w(e);
    return l === null || j(
      t,
      e,
      l.child,
      { foundSelf: !1 }
    ), t;
  }
  function j(e, t, l, a) {
    for (; l !== null; ) {
      if (l === t) a.foundSelf = !0;
      else if (l.tag === 5 || l.tag === 27 || l.tag === 6) {
        if (a.foundSelf) return e[1] = l, !0;
        e[0] = l;
      } else if ((l.tag !== 22 || l.memoizedState === null) && j(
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
  function N(e) {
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
  var D = null, k = null;
  function G(e, t, l) {
    return e === l ? !0 : e === t ? (D = e, !0) : !1;
  }
  function R(e, t, l) {
    return e === l ? (k = e, !1) : e === t ? (k !== null && (D = e), !0) : !1;
  }
  function H(e) {
    if (e === null) return null;
    do
      e = e === null ? null : e.return;
    while (e && e.tag !== 5 && e.tag !== 27 && e.tag !== 3);
    return e || null;
  }
  function A(e, t, l) {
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
  var _ = Object.assign, O = /* @__PURE__ */ Symbol.for("react.element"), K = /* @__PURE__ */ Symbol.for("react.transitional.element"), F = /* @__PURE__ */ Symbol.for("react.portal"), ie = /* @__PURE__ */ Symbol.for("react.fragment"), J = /* @__PURE__ */ Symbol.for("react.strict_mode"), ue = /* @__PURE__ */ Symbol.for("react.profiler"), me = /* @__PURE__ */ Symbol.for("react.consumer"), le = /* @__PURE__ */ Symbol.for("react.context"), I = /* @__PURE__ */ Symbol.for("react.forward_ref"), Y = /* @__PURE__ */ Symbol.for("react.suspense"), re = /* @__PURE__ */ Symbol.for("react.suspense_list"), V = /* @__PURE__ */ Symbol.for("react.memo"), ge = /* @__PURE__ */ Symbol.for("react.lazy"), Te = /* @__PURE__ */ Symbol.for("react.activity"), xe = /* @__PURE__ */ Symbol.for("react.legacy_hidden"), He = /* @__PURE__ */ Symbol.for("react.memo_cache_sentinel"), M = /* @__PURE__ */ Symbol.for("react.view_transition"), W = /* @__PURE__ */ Symbol.for("react.recoverable"), ne = Symbol.iterator;
  function oe(e) {
    return e === null || typeof e != "object" ? null : (e = ne && e[ne] || e["@@iterator"], typeof e == "function" ? e : null);
  }
  var he = /* @__PURE__ */ Symbol.for("react.client.reference");
  function Z(e) {
    if (e == null) return null;
    if (typeof e == "function")
      return e.$$typeof === he ? null : e.displayName || e.name || null;
    if (typeof e == "string") return e;
    switch (e) {
      case ie:
        return "Fragment";
      case ue:
        return "Profiler";
      case J:
        return "StrictMode";
      case Y:
        return "Suspense";
      case re:
        return "SuspenseList";
      case Te:
        return "Activity";
      case M:
        return "ViewTransition";
    }
    if (typeof e == "object")
      switch (e.$$typeof) {
        case F:
          return "Portal";
        case le:
          return e.displayName || "Context";
        case me:
          return (e._context.displayName || "Context") + ".Consumer";
        case I:
          var t = e.render;
          return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
        case V:
          return t = e.displayName || null, t !== null ? t : Z(e.type) || "Memo";
        case ge:
          t = e._payload, e = e._init;
          try {
            return Z(e(t));
          } catch {
          }
      }
    return null;
  }
  var se = Array.isArray, P = s.__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE, ce = o.__DOM_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE, Se = {
    pending: !1,
    data: null,
    method: null,
    action: null
  }, C = [], ee = -1;
  function de(e) {
    return { current: e };
  }
  function Ne(e) {
    0 > ee || (e.current = C[ee], C[ee] = null, ee--);
  }
  function Me(e, t) {
    ee++, C[ee] = e.current, e.current = t;
  }
  var at = de(null), vt = de(null), ze = de(null), Ce = de(null);
  function nt(e, t) {
    switch (Me(ze, t), Me(vt, e), Me(at, null), t.nodeType) {
      case 9:
      case 11:
        e = (e = t.documentElement) && (e = e.namespaceURI) ? Zp(e) : 0;
        break;
      default:
        if (e = t.tagName, t = t.namespaceURI)
          t = Zp(t), e = Kp(t, e);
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
    Ne(at), Me(at, e);
  }
  function ot() {
    Ne(at), Ne(vt), Ne(ze);
  }
  function Lt(e) {
    var t = e.memoizedState;
    t !== null && (Kn._currentValue = t.memoizedState, Me(Ce, e)), t = at.current;
    var l = Kp(t, e.type);
    t !== l && (Me(vt, e), Me(at, l));
  }
  function Cl(e) {
    vt.current === e && (Ne(at), Ne(vt)), Ce.current === e && (Ne(Ce), Kn._currentValue = Se);
  }
  var Jl, ml;
  function kt(e) {
    if (Jl === void 0)
      try {
        throw Error();
      } catch (l) {
        var t = l.stack.trim().match(/\n( *(at )?)/);
        Jl = t && t[1] || "", ml = -1 < l.stack.indexOf(`
    at`) ? " (<anonymous>)" : -1 < l.stack.indexOf("@") ? "@unknown:0:0" : "";
      }
    return `
` + Jl + e + ml;
  }
  var Rl = !1;
  function ci(e, t) {
    if (!e || Rl) return "";
    Rl = !0;
    var l = Error.prepareStackTrace;
    Error.prepareStackTrace = void 0;
    try {
      var a = {
        DetermineComponentFrameRoot: function() {
          try {
            if (t) {
              var ae = function() {
                throw Error();
              };
              if (Object.defineProperty(ae.prototype, "props", {
                set: function() {
                  throw Error();
                }
              }), typeof Reflect == "object" && Reflect.construct) {
                try {
                  Reflect.construct(ae, []);
                } catch (fe) {
                  var L = fe;
                }
                Reflect.construct(e, [], ae);
              } else {
                try {
                  ae.call();
                } catch (fe) {
                  L = fe;
                }
                ae = !1;
                try {
                  var $ = Object.getOwnPropertyDescriptor(
                    e.prototype,
                    "props"
                  );
                  Object.defineProperty(e.prototype, "props", {
                    configurable: !0,
                    set: function() {
                      throw Error();
                    }
                  }), ae = !0, new e();
                } finally {
                  ae && ($ !== void 0 ? Object.defineProperty(e.prototype, "props", $) : delete e.prototype.props);
                }
              }
            } else {
              try {
                throw Error();
              } catch (fe) {
                L = fe;
              }
              (ae = e()) && typeof ae.catch == "function" && ae.catch(function() {
              });
            }
          } catch (fe) {
            if (fe && L && typeof fe.stack == "string")
              return [fe.stack, L.stack];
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
      var i = a.DetermineComponentFrameRoot(), f = i[0], x = i[1];
      if (f && x) {
        var z = f.split(`
`), q = x.split(`
`);
        for (n = a = 0; a < z.length && !z[a].includes("DetermineComponentFrameRoot"); )
          a++;
        for (; n < q.length && !q[n].includes(
          "DetermineComponentFrameRoot"
        ); )
          n++;
        if (a === z.length || n === q.length)
          for (a = z.length - 1, n = q.length - 1; 1 <= a && 0 <= n && z[a] !== q[n]; )
            n--;
        for (; 1 <= a && 0 <= n; a--, n--)
          if (z[a] !== q[n]) {
            if (a !== 1 || n !== 1)
              do
                if (a--, n--, 0 > n || z[a] !== q[n]) {
                  var Q = `
` + z[a].replace(" at new ", " at ");
                  return e.displayName && Q.includes("<anonymous>") && (Q = Q.replace("<anonymous>", e.displayName)), Q;
                }
              while (1 <= a && 0 <= n);
            break;
          }
      }
    } finally {
      Rl = !1, Error.prepareStackTrace = l;
    }
    return (l = e ? e.displayName || e.name : "") ? kt(l) : "";
  }
  function qs(e, t) {
    switch (e.tag) {
      case 26:
      case 27:
      case 5:
        return kt(e.type);
      case 16:
        return kt("Lazy");
      case 13:
        return e.child !== t && t !== null ? kt("Suspense Fallback") : kt("Suspense");
      case 19:
        return kt("SuspenseList");
      case 0:
      case 15:
        return ci(e.type, !1);
      case 11:
        return ci(e.type.render, !1);
      case 1:
        return ci(e.type, !0);
      case 31:
        return kt("Activity");
      case 30:
        return kt("ViewTransition");
      default:
        return "";
    }
  }
  function zr(e) {
    try {
      var t = "", l = null;
      do
        t += qs(e, l), l = e, e = e.return;
      while (e);
      return t;
    } catch (a) {
      return `
Error generating stack: ` + a.message + `
` + a.stack;
    }
  }
  var ui = Object.prototype.hasOwnProperty, on = r.unstable_scheduleCallback, Gs = r.unstable_cancelCallback, pv = r.unstable_shouldYield, mv = r.unstable_requestPaint, Bt = r.unstable_now, vv = r.unstable_getCurrentPriorityLevel, mf = r.unstable_ImmediatePriority, vf = r.unstable_UserBlockingPriority, Nr = r.unstable_NormalPriority, bv = r.unstable_LowPriority, bf = r.unstable_IdlePriority, xv = r.log, yv = r.unstable_setDisableYieldValue, di = null, qt = null;
  function Fl(e) {
    if (typeof xv == "function" && yv(e), qt && typeof qt.setStrictMode == "function")
      try {
        qt.setStrictMode(di, e);
      } catch {
      }
  }
  var Gt = Math.clz32 ? Math.clz32 : Ev, wv = Math.log, Sv = Math.LN2;
  function Ev(e) {
    return e >>>= 0, e === 0 ? 32 : 31 - (wv(e) / Sv | 0) | 0;
  }
  var jr = 256, Ar = 262144, Cr = 4194304;
  function ja(e) {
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
  function Rr(e, t, l) {
    var a = e.pendingLanes;
    if (a === 0) return 0;
    var n = 0, i = e.suspendedLanes, f = e.pingedLanes;
    e = e.warmLanes;
    var x = a & 134217727;
    return x !== 0 ? (a = x & ~i, a !== 0 ? n = ja(a) : (f &= x, f !== 0 ? n = ja(f) : l || (l = x & ~e, l !== 0 && (n = ja(l))))) : (x = a & ~i, x !== 0 ? n = ja(x) : f !== 0 ? n = ja(f) : l || (l = a & ~e, l !== 0 && (n = ja(l)))), n === 0 ? 0 : t !== 0 && t !== n && (t & i) === 0 && (i = n & -n, l = t & -t, i >= l || i === 32 && (l & 4194048) !== 0) ? t : n;
  }
  function fi(e, t) {
    return (e.pendingLanes & ~(e.suspendedLanes & ~e.pingedLanes) & t) === 0;
  }
  function xf(e, t) {
    (t & 8) !== 0 && (t |= t & 32);
    var l = e.entangledLanes;
    if (l !== 0)
      for (e = e.entanglements, l &= t; 0 < l; ) {
        var a = 31 - Gt(l), n = 1 << a;
        t |= e[a], l &= ~n;
      }
    return t;
  }
  function Tv(e, t) {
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
  function yf() {
    var e = Cr;
    return Cr <<= 1, (Cr & 62914560) === 0 && (Cr = 4194304), e;
  }
  function Ys(e) {
    for (var t = [], l = 0; 31 > l; l++) t.push(e);
    return t;
  }
  function gi(e, t) {
    e.pendingLanes |= t, t !== 268435456 && (e.suspendedLanes = 0, e.pingedLanes = 0, e.warmLanes = 0);
  }
  function _v(e, t, l, a, n, i) {
    var f = e.pendingLanes;
    e.pendingLanes = l, e.suspendedLanes = 0, e.pingedLanes = 0, e.warmLanes = 0, e.expiredLanes &= l, e.entangledLanes &= l, e.errorRecoveryDisabledLanes &= l, e.shellSuspendCounter = 0;
    var x = e.entanglements, z = e.expirationTimes, q = e.hiddenUpdates;
    for (l = f & ~l; 0 < l; ) {
      var Q = 31 - Gt(l), ae = 1 << Q;
      x[Q] = 0, z[Q] = -1;
      var L = q[Q];
      if (L !== null)
        for (q[Q] = null, Q = 0; Q < L.length; Q++) {
          var $ = L[Q];
          $ !== null && ($.lane &= -536870913);
        }
      l &= ~ae;
    }
    a !== 0 && wf(e, a, 0), i !== 0 && n === 0 && e.tag !== 0 && (e.suspendedLanes |= i & ~(f & ~t));
  }
  function wf(e, t, l) {
    e.pendingLanes |= t, e.suspendedLanes &= ~t;
    var a = 31 - Gt(t);
    e.entangledLanes |= t, e.entanglements[a] = e.entanglements[a] | 1073741824 | l & 261930;
  }
  function Sf(e, t) {
    var l = e.entangledLanes |= t;
    for (e = e.entanglements; l; ) {
      var a = 31 - Gt(l), n = 1 << a;
      n & t | e[a] & t && (e[a] |= t), l &= ~n;
    }
  }
  function Ef(e, t) {
    var l = t & -t;
    return l = (l & 42) !== 0 ? 1 : Xs(l), (l & (e.suspendedLanes | t)) !== 0 ? 0 : l;
  }
  function Xs(e) {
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
  function $s(e) {
    return e &= -e, 2 < e ? 8 < e ? (e & 134217727) !== 0 ? 32 : 268435456 : 8 : 2;
  }
  function Tf() {
    var e = ce.p;
    return e !== 0 ? e : (e = window.event, e === void 0 ? 32 : C0(e.type));
  }
  function _f(e, t) {
    var l = ce.p;
    try {
      return ce.p = e, t();
    } finally {
      ce.p = l;
    }
  }
  var Ol = Math.random().toString(36).slice(2), bt = "__reactFiber$" + Ol, At = "__reactProps$" + Ol, sn = "__reactContainer$" + Ol, Mf = "__reactEvents$" + Ol, Mv = "__reactListeners$" + Ol, zv = "__reactHandles$" + Ol, zf = "__reactResources$" + Ol, hi = "__reactMarker$" + Ol, Or = "__reactLoad$" + Ol;
  function Dr(e) {
    delete e[bt], delete e[At], delete e[Mv], delete e[zv];
  }
  function Aa(e) {
    var t;
    if (t = e[bt]) return t;
    for (var l = e.parentNode; l; ) {
      if (t = l[sn] || l[bt]) {
        if (l = t.alternate, t.child !== null || l !== null && l.child !== null)
          for (e = d0(e); e !== null; ) {
            if (l = e[bt]) return l;
            e = d0(e);
          }
        return t;
      }
      e = l, l = e.parentNode;
    }
    return null;
  }
  function cn(e) {
    if (e = e[bt] || e[sn]) {
      var t = e.tag;
      if (t === 5 || t === 6 || t === 13 || t === 31 || t === 26 || t === 27 || t === 3)
        return e;
    }
    return null;
  }
  function pi(e) {
    var t = e.tag;
    if (t === 5 || t === 26 || t === 27 || t === 6) return e.stateNode;
    throw Error(c(33));
  }
  function un(e) {
    var t = e[zf];
    return t || (t = e[zf] = { hoistableStyles: /* @__PURE__ */ new Map(), hoistableScripts: /* @__PURE__ */ new Map() }), t;
  }
  function gt(e) {
    e[hi] = !0;
  }
  function Nf(e) {
    e[Or] = void 0;
  }
  var jf = /* @__PURE__ */ new Set(), Af = {};
  function Ca(e, t) {
    dn(e, t), dn(e + "Capture", t);
  }
  function dn(e, t) {
    for (Af[e] = t, e = 0; e < t.length; e++)
      jf.add(t[e]);
  }
  var Nv = RegExp(
    "^[:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD][:A-Z_a-z\\u00C0-\\u00D6\\u00D8-\\u00F6\\u00F8-\\u02FF\\u0370-\\u037D\\u037F-\\u1FFF\\u200C-\\u200D\\u2070-\\u218F\\u2C00-\\u2FEF\\u3001-\\uD7FF\\uF900-\\uFDCF\\uFDF0-\\uFFFD\\-.0-9\\u00B7\\u0300-\\u036F\\u203F-\\u2040]*$"
  ), Cf = {}, Rf = {};
  function jv(e) {
    return ui.call(Rf, e) ? !0 : ui.call(Cf, e) ? !1 : Nv.test(e) ? Rf[e] = !0 : (Cf[e] = !0, !1);
  }
  var Ye = !1;
  function Of() {
    var e = Ye;
    return Ye = !1, e;
  }
  function Ur(e, t, l) {
    if (jv(t))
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
  function Dl(e, t, l, a) {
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
  function Yt(e) {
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
        set: function(f) {
          l = "" + f, i.call(this, f);
        }
      }), Object.defineProperty(e, t, {
        enumerable: a.enumerable
      }), {
        getValue: function() {
          return l;
        },
        setValue: function(f) {
          l = "" + f;
        },
        stopTracking: function() {
          e._valueTracker = null, delete e[t];
        }
      };
    }
  }
  function Vs(e) {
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
  var Cv = /[\n"\\]/g;
  function Pt(e) {
    return e.replace(
      Cv,
      function(t) {
        return "\\" + t.charCodeAt(0).toString(16) + " ";
      }
    );
  }
  function Qs(e, t, l, a, n, i, f, x) {
    e.name = "", f != null && typeof f != "function" && typeof f != "symbol" && typeof f != "boolean" ? e.type = f : e.removeAttribute("type"), t != null ? f === "number" ? (t === 0 && e.value === "" || e.value != t) && (e.value = "" + Yt(t)) : e.value !== "" + Yt(t) && (e.value = "" + Yt(t)) : f !== "submit" && f !== "reset" || e.removeAttribute("value"), t != null ? f === "number" && e.value == t ? Zs(e, Yt(e.value)) : Zs(e, Yt(t)) : l != null ? Zs(e, Yt(l)) : a != null && e.removeAttribute("value"), n == null && i != null && (e.defaultChecked = !!i), n != null && (e.checked = n && typeof n != "function" && typeof n != "symbol"), x != null && typeof x != "function" && typeof x != "symbol" && typeof x != "boolean" ? e.name = "" + Yt(x) : e.removeAttribute("name");
  }
  function Hf(e, t, l, a, n, i, f, x) {
    if (i != null && typeof i != "function" && typeof i != "symbol" && typeof i != "boolean" && (e.type = i), t != null || l != null) {
      if (!(i !== "submit" && i !== "reset" || t != null)) {
        Vs(e);
        return;
      }
      l = l != null ? "" + Yt(l) : "", t = t != null ? "" + Yt(t) : l, x || t === e.value || (e.value = t), e.defaultValue = t;
    }
    a = a ?? n, a = typeof a != "function" && typeof a != "symbol" && !!a, e.checked = x ? e.checked : !!a, e.defaultChecked = !!a, f != null && typeof f != "function" && typeof f != "symbol" && typeof f != "boolean" && (e.name = f), Vs(e);
  }
  function Zs(e, t) {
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
      for (l = "" + Yt(l), t = null, n = 0; n < e.length; n++) {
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
    if (t != null && (t = "" + Yt(t), t !== e.value && (e.value = t), l == null)) {
      e.defaultValue !== t && (e.defaultValue = t);
      return;
    }
    e.defaultValue = l != null ? "" + Yt(l) : "";
  }
  function kf(e, t, l, a) {
    if (t == null) {
      if (a != null) {
        if (l != null) throw Error(c(92));
        if (se(a)) {
          if (1 < a.length) throw Error(c(93));
          a = a[0];
        }
        l = a;
      }
      l == null && (l = ""), t = l;
    }
    l = Yt(t), e.defaultValue = l, a = e.textContent, a === l && a !== "" && a !== null && (e.value = a), Vs(e);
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
  var Rv = new Set(
    "animationIterationCount aspectRatio borderImageOutset borderImageSlice borderImageWidth boxFlex boxFlexGroup boxOrdinalGroup columnCount columns flex flexGrow flexPositive flexShrink flexNegative flexOrder gridArea gridRow gridRowEnd gridRowSpan gridRowStart gridColumn gridColumnEnd gridColumnSpan gridColumnStart fontWeight lineClamp lineHeight opacity order orphans scale tabSize widows zIndex zoom fillOpacity floodOpacity stopOpacity strokeDasharray strokeDashoffset strokeMiterlimit strokeOpacity strokeWidth MozAnimationIterationCount MozBoxFlex MozBoxFlexGroup MozLineClamp msAnimationIterationCount msFlex msZoom msFlexGrow msFlexNegative msFlexOrder msFlexPositive msFlexShrink msGridColumn msGridColumnSpan msGridRow msGridRowSpan WebkitAnimationIterationCount WebkitBoxFlex WebKitBoxFlexGroup WebkitBoxOrdinalGroup WebkitColumnCount WebkitColumns WebkitFlex WebkitFlexGrow WebkitFlexPositive WebkitFlexShrink WebkitLineClamp".split(
      " "
    )
  );
  function Bf(e, t, l) {
    var a = t.indexOf("--") === 0;
    l == null || typeof l == "boolean" || l === "" ? a ? e.setProperty(t, "") : t === "float" ? e.cssFloat = "" : e[t] = "" : a ? e.setProperty(t, l) : typeof l != "number" || l === 0 || Rv.has(t) ? t === "float" ? e.cssFloat = l : e[t] = ("" + l).trim() : e[t] = l + "px";
  }
  function qf(e, t, l) {
    if (t != null && typeof t != "object")
      throw Error(c(62));
    if (e = e.style, l != null) {
      for (var a in l)
        !l.hasOwnProperty(a) || t != null && t.hasOwnProperty(a) || (a.indexOf("--") === 0 ? e.setProperty(a, "") : a === "float" ? e.cssFloat = "" : e[a] = "", Ye = !0);
      for (var n in t)
        a = t[n], t.hasOwnProperty(n) && l[n] !== a && (Bf(e, n, a), Ye = !0);
    } else
      for (var i in t)
        t.hasOwnProperty(i) && Bf(e, i, t[i]);
  }
  function Ks(e) {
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
  var Ov = /* @__PURE__ */ new Map([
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
  ]), Dv = /^[\u0000-\u001F ]*j[\r\n\t]*a[\r\n\t]*v[\r\n\t]*a[\r\n\t]*s[\r\n\t]*c[\r\n\t]*r[\r\n\t]*i[\r\n\t]*p[\r\n\t]*t[\r\n\t]*:/i;
  function Lr(e) {
    return Dv.test("" + e) ? "javascript:throw new Error('React has blocked a javascript: URL as a security precaution.')" : e;
  }
  function vl() {
  }
  var Js = null;
  function Fs(e) {
    return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
  }
  var hn = null, pn = null;
  function Gf(e) {
    var t = cn(e);
    if (t && (e = t.stateNode)) {
      var l = e[At] || null;
      e: switch (e = t.stateNode, t.type) {
        case "input":
          if (Qs(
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
              'input[name="' + Pt(
                "" + t
              ) + '"][type="radio"]'
            ), t = 0; t < l.length; t++) {
              var a = l[t];
              if (a !== e && a.form === e.form) {
                var n = a[At] || null;
                if (!n) throw Error(c(90));
                Qs(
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
  var Ws = !1;
  function Yf(e, t, l) {
    if (Ws) return e(t, l);
    Ws = !0;
    try {
      var a = e(t);
      return a;
    } finally {
      if (Ws = !1, (hn !== null || pn !== null) && (ko(), hn && (t = hn, e = pn, pn = hn = null, Gf(t), e)))
        for (t = 0; t < e.length; t++) Gf(e[t]);
    }
  }
  function mi(e, t) {
    var l = e.stateNode;
    if (l === null) return null;
    var a = l[At] || null;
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
  var Ul = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Is = !1;
  if (Ul)
    try {
      var vi = {};
      Object.defineProperty(vi, "passive", {
        get: function() {
          Is = !0;
        }
      }), window.addEventListener("test", vi, vi), window.removeEventListener("test", vi, vi);
    } catch {
      Is = !1;
    }
  var Wl = null, Ps = null, kr = null;
  function Xf() {
    if (kr) return kr;
    var e, t = Ps, l = t.length, a, n = "value" in Wl ? Wl.value : Wl.textContent, i = n.length;
    for (e = 0; e < l && t[e] === n[e]; e++) ;
    var f = l - e;
    for (a = 1; a <= f && t[l - a] === n[i - a]; a++) ;
    return kr = n.slice(e, 1 < a ? 1 - a : void 0);
  }
  function Br(e) {
    var t = e.keyCode;
    return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
  }
  function qr() {
    return !0;
  }
  function $f() {
    return !1;
  }
  function Mt(e) {
    function t(l, a, n, i, f) {
      this._reactName = l, this._targetInst = n, this.type = a, this.nativeEvent = i, this.target = f, this.currentTarget = null;
      for (var x in e)
        e.hasOwnProperty(x) && (l = e[x], this[x] = l ? l(i) : i[x]);
      return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? qr : $f, this.isPropagationStopped = $f, this;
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
  var Il = {
    eventPhase: 0,
    bubbles: 0,
    cancelable: 0,
    timeStamp: function(e) {
      return e.timeStamp || Date.now();
    },
    defaultPrevented: 0,
    isTrusted: 0
  }, Gr = Mt(Il), bi = _({}, Il, { view: 0, detail: 0 }), Uv = Mt(bi), ec, tc, xi, Yr = _({}, bi, {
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
    getModifierState: ac,
    button: 0,
    buttons: 0,
    relatedTarget: function(e) {
      return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
    },
    movementX: function(e) {
      return "movementX" in e ? e.movementX : (e !== xi && (xi && e.type === "mousemove" ? (ec = e.screenX - xi.screenX, tc = e.screenY - xi.screenY) : tc = ec = 0, xi = e), ec);
    },
    movementY: function(e) {
      return "movementY" in e ? e.movementY : tc;
    }
  }), Vf = Mt(Yr), Hv = _({}, Yr, { dataTransfer: 0 }), Lv = Mt(Hv), kv = _({}, bi, { relatedTarget: 0 }), lc = Mt(kv), Bv = _({}, Il, {
    animationName: 0,
    elapsedTime: 0,
    pseudoElement: 0
  }), qv = Mt(Bv), Gv = _({}, Il, {
    clipboardData: function(e) {
      return "clipboardData" in e ? e.clipboardData : window.clipboardData;
    }
  }), Yv = Mt(Gv), Xv = _({}, Il, { data: 0 }), Qf = Mt(Xv), $v = {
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
  }, Qv = {
    Alt: "altKey",
    Control: "ctrlKey",
    Meta: "metaKey",
    Shift: "shiftKey"
  };
  function Zv(e) {
    var t = this.nativeEvent;
    return t.getModifierState ? t.getModifierState(e) : (e = Qv[e]) ? !!t[e] : !1;
  }
  function ac() {
    return Zv;
  }
  var Kv = _({}, bi, {
    key: function(e) {
      if (e.key) {
        var t = $v[e.key] || e.key;
        if (t !== "Unidentified") return t;
      }
      return e.type === "keypress" ? (e = Br(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? Vv[e.keyCode] || "Unidentified" : "";
    },
    code: 0,
    location: 0,
    ctrlKey: 0,
    shiftKey: 0,
    altKey: 0,
    metaKey: 0,
    repeat: 0,
    locale: 0,
    getModifierState: ac,
    charCode: function(e) {
      return e.type === "keypress" ? Br(e) : 0;
    },
    keyCode: function(e) {
      return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
    },
    which: function(e) {
      return e.type === "keypress" ? Br(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
    }
  }), Jv = Mt(Kv), Fv = _({}, Yr, {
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
  }), Zf = Mt(Fv), Wv = _({}, Il, { submitter: 0 }), Iv = Mt(Wv), Pv = _({}, bi, {
    touches: 0,
    targetTouches: 0,
    changedTouches: 0,
    altKey: 0,
    metaKey: 0,
    ctrlKey: 0,
    shiftKey: 0,
    getModifierState: ac
  }), eb = Mt(Pv), tb = _({}, Il, {
    propertyName: 0,
    elapsedTime: 0,
    pseudoElement: 0
  }), lb = Mt(tb), ab = _({}, Yr, {
    deltaX: function(e) {
      return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
    },
    deltaY: function(e) {
      return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
    },
    deltaZ: 0,
    deltaMode: 0
  }), nb = Mt(ab), ib = _({}, Il, {
    newState: 0,
    oldState: 0,
    source: 0
  }), rb = Mt(ib), ob = [9, 13, 27, 32], nc = Ul && "CompositionEvent" in window, yi = null;
  Ul && "documentMode" in document && (yi = document.documentMode);
  var sb = Ul && "TextEvent" in window && !yi, Kf = Ul && (!nc || yi && 8 < yi && 11 >= yi), Jf = " ", Ff = !1;
  function Wf(e, t) {
    switch (e) {
      case "keyup":
        return ob.indexOf(t.keyCode) !== -1;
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
  function cb(e, t) {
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
  function ub(e, t) {
    if (mn)
      return e === "compositionend" || !nc && Wf(e, t) ? (e = Xf(), kr = Ps = Wl = null, mn = !1, e) : null;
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
  var db = {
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
    return t === "input" ? !!db[e.type] : t === "textarea";
  }
  function eg(e, t, l, a) {
    hn ? pn ? pn.push(a) : pn = [a] : hn = a, t = $o(t, "onChange"), 0 < t.length && (l = new Gr(
      "onChange",
      "change",
      null,
      l,
      a
    ), e.push({ event: l, listeners: t }));
  }
  var wi = null, Si = null;
  function fb(e) {
    Gp(e, 0);
  }
  function Xr(e) {
    var t = pi(e);
    if (Uf(t)) return e;
  }
  function tg(e, t) {
    if (e === "change") return t;
  }
  var lg = !1;
  if (Ul) {
    var ic;
    if (Ul) {
      var rc = "oninput" in document;
      if (!rc) {
        var ag = document.createElement("div");
        ag.setAttribute("oninput", "return;"), rc = typeof ag.oninput == "function";
      }
      ic = rc;
    } else ic = !1;
    lg = ic && (!document.documentMode || 9 < document.documentMode);
  }
  function ng() {
    wi && (wi.detachEvent("onpropertychange", ig), Si = wi = null);
  }
  function ig(e) {
    if (e.propertyName === "value" && Xr(Si)) {
      var t = [];
      eg(
        t,
        Si,
        e,
        Fs(e)
      ), Yf(fb, t);
    }
  }
  function gb(e, t, l) {
    e === "focusin" ? (ng(), wi = t, Si = l, wi.attachEvent("onpropertychange", ig)) : e === "focusout" && ng();
  }
  function hb(e) {
    if (e === "selectionchange" || e === "keyup" || e === "keydown")
      return Xr(Si);
  }
  function pb(e, t) {
    if (e === "click") return Xr(t);
  }
  function mb(e, t) {
    if (e === "input" || e === "change")
      return Xr(t);
  }
  function vb(e, t) {
    return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
  }
  var Xt = typeof Object.is == "function" ? Object.is : vb;
  function Ei(e, t) {
    if (Xt(e, t)) return !0;
    if (typeof e != "object" || e === null || typeof t != "object" || t === null)
      return !1;
    var l = Object.keys(e), a = Object.keys(t);
    if (l.length !== a.length) return !1;
    for (a = 0; a < l.length; a++) {
      var n = l[a];
      if (!ui.call(t, n) || !Xt(e[n], t[n]))
        return !1;
    }
    return !0;
  }
  function oc(e) {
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
    for (var t = oc(e.document); t instanceof e.HTMLIFrameElement; ) {
      try {
        var l = typeof t.contentWindow.location.href == "string";
      } catch {
        l = !1;
      }
      if (l) e = t.contentWindow;
      else break;
      t = oc(e.document);
    }
    return t;
  }
  function sc(e) {
    var t = e && e.nodeName && e.nodeName.toLowerCase();
    return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
  }
  var bb = Ul && "documentMode" in document && 11 >= document.documentMode, vn = null, cc = null, Ti = null, uc = !1;
  function ug(e, t, l) {
    var a = l.window === l ? l.document : l.nodeType === 9 ? l : l.ownerDocument;
    uc || vn == null || vn !== oc(a) || (a = vn, "selectionStart" in a && sc(a) ? a = { start: a.selectionStart, end: a.selectionEnd } : (a = (a.ownerDocument && a.ownerDocument.defaultView || window).getSelection(), a = {
      anchorNode: a.anchorNode,
      anchorOffset: a.anchorOffset,
      focusNode: a.focusNode,
      focusOffset: a.focusOffset
    }), Ti && Ei(Ti, a) || (Ti = a, a = $o(cc, "onSelect"), 0 < a.length && (t = new Gr(
      "onSelect",
      "select",
      null,
      t,
      l
    ), e.push({ event: t, listeners: a }), t.target = vn)));
  }
  function Ra(e, t) {
    var l = {};
    return l[e.toLowerCase()] = t.toLowerCase(), l["Webkit" + e] = "webkit" + t, l["Moz" + e] = "moz" + t, l;
  }
  var bn = {
    animationend: Ra("Animation", "AnimationEnd"),
    animationiteration: Ra("Animation", "AnimationIteration"),
    animationstart: Ra("Animation", "AnimationStart"),
    transitionrun: Ra("Transition", "TransitionRun"),
    transitionstart: Ra("Transition", "TransitionStart"),
    transitioncancel: Ra("Transition", "TransitionCancel"),
    transitionend: Ra("Transition", "TransitionEnd")
  }, dc = {}, dg = {};
  Ul && (dg = document.createElement("div").style, "AnimationEvent" in window || (delete bn.animationend.animation, delete bn.animationiteration.animation, delete bn.animationstart.animation), "TransitionEvent" in window || delete bn.transitionend.transition);
  function Oa(e) {
    if (dc[e]) return dc[e];
    if (!bn[e]) return e;
    var t = bn[e], l;
    for (l in t)
      if (t.hasOwnProperty(l) && l in dg)
        return dc[e] = t[l];
    return e;
  }
  var fg = Oa("animationend"), gg = Oa("animationiteration"), hg = Oa("animationstart"), xb = Oa("transitionrun"), yb = Oa("transitionstart"), wb = Oa("transitioncancel"), pg = Oa("transitionend"), mg = /* @__PURE__ */ new Map(), fc = "abort auxClick beforeToggle cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error fullscreenChange fullscreenError gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(
    " "
  );
  fc.push("scrollEnd");
  function cl(e, t) {
    mg.set(e, t), Ca(t, [e]);
  }
  var Sb = 0;
  function Hl(e, t) {
    if (e.name != null && e.name !== "auto") return e.name;
    if (t.autoName !== null) return t.autoName;
    e = gl.identifierPrefix;
    var l = Sb++;
    return e = "_" + e + "t_" + l.toString(32) + "_", t.autoName = e;
  }
  function vg(e) {
    if (e == null || typeof e == "string")
      return e;
    var t = null, l = kn;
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
  function Ll(e, t) {
    return e = vg(e), t = vg(t), t == null ? e === "auto" ? null : e : t === "auto" ? null : t;
  }
  var $r = typeof reportError == "function" ? reportError : function(e) {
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
  }, el = [], xn = 0, gc = 0;
  function Vr() {
    for (var e = xn, t = gc = xn = 0; t < e; ) {
      var l = el[t];
      el[t++] = null;
      var a = el[t];
      el[t++] = null;
      var n = el[t];
      el[t++] = null;
      var i = el[t];
      if (el[t++] = null, a !== null && n !== null) {
        var f = a.pending;
        f === null ? n.next = n : (n.next = f.next, f.next = n), a.pending = n;
      }
      i !== 0 && bg(l, n, i);
    }
  }
  function Qr(e, t, l, a) {
    el[xn++] = e, el[xn++] = t, el[xn++] = l, el[xn++] = a, gc |= a, e.lanes |= a, e = e.alternate, e !== null && (e.lanes |= a);
  }
  function hc(e, t, l, a) {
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
    return e.tag === 3 ? (i = e.stateNode, n && t !== null && (n = 31 - Gt(l), e = i.hiddenUpdates, a = e[n], a === null ? e[n] = [t] : a.push(t), t.lane = l | 536870912), i) : null;
  }
  function Zr(e) {
    if (50 < Qi)
      throw Qi = 0, Lo = null, Error(c(185));
    for (var t = e.return; t !== null; )
      e = t, t = e.return;
    return e.tag === 3 ? e.stateNode : null;
  }
  var yn = {};
  function Eb(e, t, l, a) {
    this.tag = e, this.key = l, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.refCleanup = this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = a, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
  }
  function Ct(e, t, l, a) {
    return new Eb(e, t, l, a);
  }
  function pc(e) {
    return e = e.prototype, !(!e || !e.isReactComponent);
  }
  function kl(e, t) {
    var l = e.alternate;
    return l === null ? (l = Ct(
      e.tag,
      t,
      e.key,
      e.mode
    ), l.elementType = e.elementType, l.type = e.type, l.stateNode = e.stateNode, l.alternate = e, e.alternate = l) : (l.pendingProps = t, l.type = e.type, l.flags = 0, l.subtreeFlags = 0, l.deletions = null), l.flags = e.flags & 1206910976, l.childLanes = e.childLanes, l.lanes = e.lanes, l.child = e.child, l.memoizedProps = e.memoizedProps, l.memoizedState = e.memoizedState, l.updateQueue = e.updateQueue, t = e.dependencies, l.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, l.sibling = e.sibling, l.index = e.index, l.ref = e.ref, l.refCleanup = e.refCleanup, l;
  }
  function xg(e, t) {
    e.flags &= 1206910978;
    var l = e.alternate;
    return l === null ? (e.childLanes = 0, e.lanes = t, e.child = null, e.subtreeFlags = 0, e.memoizedProps = null, e.memoizedState = null, e.updateQueue = null, e.dependencies = null, e.stateNode = null) : (e.childLanes = l.childLanes, e.lanes = l.lanes, e.child = l.child, e.subtreeFlags = 0, e.deletions = null, e.memoizedProps = l.memoizedProps, e.memoizedState = l.memoizedState, e.updateQueue = l.updateQueue, e.type = l.type, t = l.dependencies, e.dependencies = t === null ? null : {
      lanes: t.lanes,
      firstContext: t.firstContext
    }), e;
  }
  function Kr(e, t, l, a, n, i) {
    var f = 0;
    if (a = e, typeof a == "function") pc(a) && (f = 1);
    else if (typeof a == "string")
      f = Wx(
        e,
        l,
        at.current
      ) ? 26 : e === "html" || e === "head" || e === "body" ? 27 : 5;
    else
      e: switch (a) {
        case Te:
          return e = Ct(31, l, t, n), e.elementType = Te, e.lanes = i, e;
        case ie:
          return Ua(l.children, n, i, t);
        case J:
          f = 8, n |= 24;
          break;
        case ue:
          return e = Ct(12, l, t, n | 2), e.elementType = ue, e.lanes = i, e;
        case Y:
          return e = Ct(13, l, t, n), e.elementType = Y, e.lanes = i, e;
        case re:
          return e = Ct(19, l, t, n), e.elementType = re, e.lanes = i, e;
        case xe:
        case M:
          return e = n | 32, e = Ct(30, l, t, e), e.elementType = M, e.lanes = i, e.stateNode = {
            autoName: null,
            paired: null,
            clones: null,
            ref: null
          }, e;
        default:
          if (typeof a == "object" && a !== null)
            switch (a.$$typeof) {
              case le:
                f = 10;
                break e;
              case me:
                f = 9;
                break e;
              case I:
                f = 11;
                break e;
              case V:
                f = 14;
                break e;
              case ge:
                f = 16, a = null;
                break e;
            }
          f = 29, l = Error(
            c(130, e === null ? "null" : typeof e, "")
          ), a = null;
      }
    return t = Ct(f, l, t, n), t.elementType = e, t.type = a, t.lanes = i, t;
  }
  function Ua(e, t, l, a) {
    return e = Ct(7, e, a, t), e.lanes = l, e;
  }
  function mc(e, t, l) {
    return e = Ct(6, e, null, t), e.lanes = l, e;
  }
  function yg(e) {
    var t = Ct(18, null, null, 0);
    return t.stateNode = e, t;
  }
  function vc(e, t, l) {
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
  function tl(e, t) {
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
  var wn = [], Sn = 0, Jr = null, _i = 0, ll = [], al = 0, Pl = null, bl = 1, xl = "";
  function Bl(e, t) {
    wn[Sn++] = _i, wn[Sn++] = Jr, Jr = e, _i = t;
  }
  function Sg(e, t, l) {
    ll[al++] = bl, ll[al++] = xl, ll[al++] = Pl, Pl = e;
    var a = bl;
    e = xl;
    var n = 32 - Gt(a) - 1;
    a &= ~(1 << n), l += 1;
    var i = 32 - Gt(t) + n;
    if (30 < i) {
      var f = n - n % 5;
      i = (a & (1 << f) - 1).toString(32), a >>= f, n -= f, bl = 1 << 32 - Gt(t) + n | l << n | a, xl = i + e;
    } else
      bl = 1 << i | l << n | a, xl = e;
  }
  function Fr(e) {
    e.return !== null && (Bl(e, 1), Sg(e, 1, 0));
  }
  function bc(e) {
    for (; e === Jr; )
      Jr = wn[--Sn], wn[Sn] = null, _i = wn[--Sn], wn[Sn] = null;
    for (; e === Pl; )
      Pl = ll[--al], ll[al] = null, xl = ll[--al], ll[al] = null, bl = ll[--al], ll[al] = null;
  }
  function Eg(e, t) {
    ll[al++] = bl, ll[al++] = xl, ll[al++] = Pl, bl = t.id, xl = t.overflow, Pl = e;
  }
  var ht = null, Fe = null, Oe = !1, ea = null, nl = !1, xc = Error(c(519));
  function ta(e) {
    var t = Error(
      c(
        418,
        1 < arguments.length && arguments[1] !== void 0 && arguments[1] ? "text" : "HTML",
        ""
      )
    );
    throw Mi(tl(t, e)), xc;
  }
  function Tg(e) {
    var t = e.stateNode, l = e.type, a = e.memoizedProps;
    switch (t[bt] = e, t[At] = a, l) {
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
        for (l = 0; l < Ki.length; l++)
          Ue(Ki[l], t);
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
        Ue("invalid", t), kf(t, a.value, a.defaultValue, a.children);
    }
    l = a.children, typeof l != "string" && typeof l != "number" && typeof l != "bigint" || t.textContent === "" + l || a.suppressHydrationWarning === !0 || Vp(t.textContent, l) ? (a.popover != null && (Ue("beforetoggle", t), Ue("toggle", t)), a.onScroll != null && Ue("scroll", t), a.onScrollEnd != null && Ue("scrollend", t), a.onClick != null && (t.onclick = vl), t = !0) : t = !1, t || ta(e, !0);
  }
  function Wr(e) {
    for (ht = e.return; ht; )
      switch (ht.tag) {
        case 5:
        case 31:
        case 13:
          nl = !1;
          return;
        case 27:
        case 3:
          nl = !0;
          return;
        default:
          ht = ht.return;
      }
  }
  function En(e) {
    if (e !== ht) return !1;
    if (!Oe) return Wr(e), Oe = !0, !1;
    var t = e.tag, l;
    if ((l = t !== 3 && t !== 27) && ((l = t === 5) && (l = e.type, l = !(l !== "form" && l !== "button") || Ju(e.type, e.memoizedProps)), l = !l), l && Fe && ta(e), Wr(e), t === 13) {
      if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(317));
      Fe = u0(e);
    } else if (t === 31) {
      if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(317));
      Fe = u0(e);
    } else
      t === 27 ? (t = Fe, va(e.type) ? (e = nd, nd = null, Fe = e) : Fe = t) : Fe = ht ? rl(e.stateNode.nextSibling) : null;
    return !0;
  }
  function Ha() {
    Fe = ht = null, Oe = !1;
  }
  function yc() {
    var e = ea;
    return e !== null && (Dt === null ? Dt = e : Dt.push.apply(
      Dt,
      e
    ), ea = null), e;
  }
  function Mi(e) {
    ea === null ? ea = [e] : ea.push(e);
  }
  var wc = de(null), La = null, ql = null;
  function la(e, t, l) {
    Me(wc, t._currentValue), t._currentValue = l;
  }
  function Gl(e) {
    e._currentValue = wc.current, Ne(wc);
  }
  function Ir(e, t, l) {
    for (; e !== null; ) {
      var a = e.alternate;
      if ((e.childLanes & t) !== t ? (e.childLanes |= t, a !== null && (a.childLanes |= t)) : a !== null && (a.childLanes & t) !== t && (a.childLanes |= t), e === l) break;
      e = e.return;
    }
  }
  function Sc(e, t, l, a) {
    var n = e.child;
    for (n !== null && (n.return = e); n !== null; ) {
      var i = n.dependencies;
      if (i !== null) {
        var f = n.child;
        i = i.firstContext;
        e: for (; i !== null; ) {
          var x = i;
          i = n;
          for (var z = 0; z < t.length; z++)
            if (x.context === t[z]) {
              i.lanes |= l, x = i.alternate, x !== null && (x.lanes |= l), Ir(
                i.return,
                l,
                e
              ), a || (f = null);
              break e;
            }
          i = x.next;
        }
      } else if (n.tag === 18) {
        if (f = n.return, f === null) throw Error(c(341));
        f.lanes |= l, i = f.alternate, i !== null && (i.lanes |= l), Ir(f, l, e), f = null;
      } else
        n.tag === 13 && n.memoizedState !== null && n.memoizedState.dehydrated === null ? (n.lanes |= l, f = n.alternate, f !== null && (f.lanes |= l), Ir(
          n.return,
          l,
          e
        ), f = n.child, f = f !== null ? f.sibling : null) : f = n.child;
      if (f !== null) f.return = n;
      else
        for (f = n; f !== null; ) {
          if (f === e) {
            f = null;
            break;
          }
          if (n = f.sibling, n !== null) {
            n.return = f.return, f = n;
            break;
          }
          f = f.return;
        }
      n = f;
    }
  }
  function ka(e, t, l, a) {
    e = null;
    for (var n = t, i = !1; n !== null; ) {
      if (!i) {
        if ((n.flags & 524288) !== 0) i = !0;
        else if ((n.flags & 262144) !== 0) break;
      }
      if (n.tag === 10) {
        var f = n.alternate;
        if (f === null) throw Error(c(387));
        if (f = f.memoizedProps, f !== null) {
          var x = n.type;
          Xt(n.pendingProps.value, f.value) || (e !== null ? e.push(x) : e = [x]);
        }
      } else if (n === Ce.current) {
        if (f = n.alternate, f === null) throw Error(c(387));
        f.memoizedState.memoizedState !== n.memoizedState.memoizedState && (e !== null ? e.push(Kn) : e = [Kn]);
      }
      n = n.return;
    }
    return e !== null && Sc(
      t,
      e,
      l,
      a
    ), t.flags |= 262144, e !== null;
  }
  function Pr(e) {
    for (e = e.firstContext; e !== null; ) {
      if (!Xt(
        e.context._currentValue,
        e.memoizedValue
      ))
        return !0;
      e = e.next;
    }
    return !1;
  }
  function Ba(e) {
    La = e, ql = null, e = e.dependencies, e !== null && (e.firstContext = null);
  }
  function xt(e) {
    return _g(La, e);
  }
  function eo(e, t) {
    return La === null && Ba(e), _g(e, t);
  }
  function _g(e, t) {
    var l = t._currentValue;
    if (t = { context: t, memoizedValue: l, next: null }, ql === null) {
      if (e === null) throw Error(c(308));
      ql = t, e.dependencies = { lanes: 0, firstContext: t }, e.flags |= 524288;
    } else ql = ql.next = t;
    return l;
  }
  var Tb = typeof AbortController < "u" ? AbortController : function() {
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
  }, _b = r.unstable_scheduleCallback, Mb = r.unstable_NormalPriority, st = {
    $$typeof: le,
    Consumer: null,
    Provider: null,
    _currentValue: null,
    _currentValue2: null,
    _threadCount: 0
  };
  function Ec() {
    return {
      controller: new Tb(),
      data: /* @__PURE__ */ new Map(),
      refCount: 0
    };
  }
  function zi(e) {
    e.refCount--, e.refCount === 0 && _b(Mb, function() {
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
  var Ni = null;
  function zb(e) {
    var t = e.transitionTypes;
    return e.transitionTypes = null, t;
  }
  var ji = null, Tc = 0, qa = 0, Tn = null;
  function Nb(e, t) {
    if (ji === null) {
      var l = ji = [];
      Tc = 0, qa = qu(), Tn = {
        status: "pending",
        value: void 0,
        then: function(a) {
          l.push(a);
        }
      };
    }
    return Tc++, t.then(zg, zg), t;
  }
  function zg() {
    if (--Tc === 0 && (Ni = null, ji !== null)) {
      Tn !== null && (Tn.status = "fulfilled");
      var e = ji;
      ji = null, qa = 0, Tn = null;
      for (var t = 0; t < e.length; t++) (0, e[t])();
    }
  }
  function jb(e, t) {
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
  var Ng = P.S;
  P.S = function(e, t) {
    if (yp = Bt(), typeof t == "object" && t !== null && typeof t.then == "function" && Nb(e, t), Ni !== null)
      for (var l = Yn; l !== null; )
        Mg(l, Ni), l = l.next;
    if (l = e.types, l !== null) {
      for (var a = Yn; a !== null; )
        Mg(a, l), a = a.next;
      if (qa !== 0) {
        a = Ni, a === null && (a = Ni = []);
        for (var n = 0; n < l.length; n++) {
          var i = l[n];
          a.indexOf(i) === -1 && a.push(i);
        }
      }
    }
    Ng !== null && Ng(e, t);
  };
  var Ga = de(null);
  function _c() {
    var e = Ga.current;
    return e !== null ? e : Je.pooledCache;
  }
  function to(e, t) {
    t === null ? Me(Ga, Ga.current) : Me(Ga, t.pool);
  }
  function jg() {
    var e = _c();
    return e === null ? null : { parent: st._currentValue, pool: e };
  }
  var _n = Error(c(460)), Mc = Error(c(474)), lo = Error(c(542)), ao = { then: function() {
  } };
  function Ag(e) {
    return e = e.status, e === "fulfilled" || e === "rejected";
  }
  function Cg(e, t, l) {
    switch (l = e[l], l === void 0 ? e.push(t) : l !== t && (t.then(vl, vl), t = l), t.status) {
      case "fulfilled":
        return t.value;
      case "rejected":
        throw e = t.reason, Og(e), e === void 0 && !("reason" in t) ? Error(c(600)) : e;
      default:
        if (typeof t.status == "string") t.then(vl, vl);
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
  function Rg() {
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
  function aa(e, t) {
    t = t.props.ref, e.ref = t !== void 0 ? t : null;
  }
  function io(e, t) {
    throw t.$$typeof === O ? Error(c(525)) : (e = Object.prototype.toString.call(t), Error(
      c(
        31,
        e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e
      )
    ));
  }
  function Dg(e) {
    function t(B, U) {
      if (e) {
        var X = B.deletions;
        X === null ? (B.deletions = [U], B.flags |= 16) : X.push(U);
      }
    }
    function l(B, U) {
      if (!e) return null;
      for (; U !== null; )
        t(B, U), U = U.sibling;
      return null;
    }
    function a(B) {
      for (var U = /* @__PURE__ */ new Map(); B !== null; )
        B.key === null ? U.set(B.index, B) : U.set(B.key, B), B = B.sibling;
      return U;
    }
    function n(B, U) {
      return B = kl(B, U), B.index = 0, B.sibling = null, B;
    }
    function i(B, U, X) {
      return B.index = X, e ? (X = B.alternate, X !== null ? (X = X.index, X < U ? (B.flags |= 2, U) : X) : (B.flags |= 134217730, U)) : (B.flags |= 1048576, U);
    }
    function f(B) {
      return e && B.alternate === null && (B.flags |= 134217730), B;
    }
    function x(B, U, X, te) {
      return U === null || U.tag !== 6 ? (U = mc(X, B.mode, te), U.return = B, U) : (U = n(U, X), U.return = B, U);
    }
    function z(B, U, X, te) {
      var pe = X.type;
      return pe === ie ? (B = Q(
        B,
        U,
        X.props.children,
        te,
        X.key
      ), aa(B, X), B) : U !== null && (U.elementType === pe || typeof pe == "object" && pe !== null && pe.$$typeof === ge && Ya(pe) === U.type) ? (U = n(U, X.props), aa(U, X), U.return = B, U) : (U = Kr(
        X.type,
        X.key,
        X.props,
        null,
        B.mode,
        te
      ), aa(U, X), U.return = B, U);
    }
    function q(B, U, X, te) {
      return U === null || U.tag !== 4 || U.stateNode.containerInfo !== X.containerInfo || U.stateNode.implementation !== X.implementation ? (U = vc(X, B.mode, te), U.return = B, U) : (U = n(U, X.children || []), U.return = B, U);
    }
    function Q(B, U, X, te, pe) {
      return U === null || U.tag !== 7 ? (U = Ua(
        X,
        B.mode,
        te,
        pe
      ), U.return = B, U) : (U = n(U, X), U.return = B, U);
    }
    function ae(B, U, X) {
      if (typeof U == "string" && U !== "" || typeof U == "number" || typeof U == "bigint")
        return U = mc(
          "" + U,
          B.mode,
          X
        ), U.return = B, U;
      if (typeof U == "object" && U !== null) {
        switch (U.$$typeof) {
          case K:
            return X = Kr(
              U.type,
              U.key,
              U.props,
              null,
              B.mode,
              X
            ), aa(X, U), X.return = B, X;
          case F:
            return U = vc(
              U,
              B.mode,
              X
            ), U.return = B, U;
          case ge:
            return U = Ya(U), ae(B, U, X);
        }
        if (se(U) || oe(U))
          return U = Ua(
            U,
            B.mode,
            X,
            null
          ), U.return = B, U;
        if (typeof U.then == "function")
          return ae(B, no(U), X);
        if (U.$$typeof === le)
          return ae(
            B,
            eo(B, U),
            X
          );
        io(B, U);
      }
      return null;
    }
    function L(B, U, X, te) {
      var pe = U !== null ? U.key : null;
      if (typeof X == "string" && X !== "" || typeof X == "number" || typeof X == "bigint")
        return pe !== null ? null : x(B, U, "" + X, te);
      if (typeof X == "object" && X !== null) {
        switch (X.$$typeof) {
          case K:
            return X.key === pe ? z(B, U, X, te) : null;
          case F:
            return X.key === pe ? q(B, U, X, te) : null;
          case ge:
            return X = Ya(X), L(B, U, X, te);
        }
        if (se(X) || oe(X))
          return pe !== null ? null : Q(B, U, X, te, null);
        if (typeof X.then == "function")
          return L(
            B,
            U,
            no(X),
            te
          );
        if (X.$$typeof === le)
          return L(
            B,
            U,
            eo(B, X),
            te
          );
        io(B, X);
      }
      return null;
    }
    function $(B, U, X, te, pe) {
      if (typeof te == "string" && te !== "" || typeof te == "number" || typeof te == "bigint")
        return B = B.get(X) || null, x(U, B, "" + te, pe);
      if (typeof te == "object" && te !== null) {
        switch (te.$$typeof) {
          case K:
            return B = B.get(
              te.key === null ? X : te.key
            ) || null, z(U, B, te, pe);
          case F:
            return B = B.get(
              te.key === null ? X : te.key
            ) || null, q(U, B, te, pe);
          case ge:
            return te = Ya(te), $(
              B,
              U,
              X,
              te,
              pe
            );
        }
        if (se(te) || oe(te))
          return B = B.get(X) || null, Q(U, B, te, pe, null);
        if (typeof te.then == "function")
          return $(
            B,
            U,
            X,
            no(te),
            pe
          );
        if (te.$$typeof === le)
          return $(
            B,
            U,
            X,
            eo(U, te),
            pe
          );
        io(U, te);
      }
      return null;
    }
    function fe(B, U, X, te) {
      for (var pe = null, ke = null, ye = U, Ee = U = 0, dt = null; ye !== null && Ee < X.length; Ee++) {
        ye.index > Ee ? (dt = ye, ye = null) : dt = ye.sibling;
        var qe = L(
          B,
          ye,
          X[Ee],
          te
        );
        if (qe === null) {
          ye === null && (ye = dt);
          break;
        }
        e && ye && qe.alternate === null && t(B, ye), U = i(qe, U, Ee), ke === null ? pe = qe : ke.sibling = qe, ke = qe, ye = dt;
      }
      if (Ee === X.length)
        return l(B, ye), Oe && Bl(B, Ee), pe;
      if (ye === null) {
        for (; Ee < X.length; Ee++)
          ye = ae(B, X[Ee], te), ye !== null && (U = i(
            ye,
            U,
            Ee
          ), ke === null ? pe = ye : ke.sibling = ye, ke = ye);
        return Oe && Bl(B, Ee), pe;
      }
      for (ye = a(ye); Ee < X.length; Ee++)
        dt = $(
          ye,
          B,
          Ee,
          X[Ee],
          te
        ), dt !== null && (e && (qe = dt.alternate, qe !== null && ye.delete(qe.key === null ? Ee : qe.key)), U = i(
          dt,
          U,
          Ee
        ), ke === null ? pe = dt : ke.sibling = dt, ke = dt);
      return e && ye.forEach(function(Sa) {
        return t(B, Sa);
      }), Oe && Bl(B, Ee), pe;
    }
    function ve(B, U, X, te) {
      if (X == null) throw Error(c(151));
      for (var pe = null, ke = null, ye = U, Ee = U = 0, dt = null, qe = X.next(); ye !== null && !qe.done; Ee++, qe = X.next()) {
        ye.index > Ee ? (dt = ye, ye = null) : dt = ye.sibling;
        var Sa = L(B, ye, qe.value, te);
        if (Sa === null) {
          ye === null && (ye = dt);
          break;
        }
        e && ye && Sa.alternate === null && t(B, ye), U = i(Sa, U, Ee), ke === null ? pe = Sa : ke.sibling = Sa, ke = Sa, ye = dt;
      }
      if (qe.done)
        return l(B, ye), Oe && Bl(B, Ee), pe;
      if (ye === null) {
        for (; !qe.done; Ee++, qe = X.next())
          qe = ae(B, qe.value, te), qe !== null && (U = i(qe, U, Ee), ke === null ? pe = qe : ke.sibling = qe, ke = qe);
        return Oe && Bl(B, Ee), pe;
      }
      for (ye = a(ye); !qe.done; Ee++, qe = X.next())
        qe = $(ye, B, Ee, qe.value, te), qe !== null && (e && (dt = qe.alternate, dt !== null && ye.delete(
          dt.key === null ? Ee : dt.key
        )), U = i(qe, U, Ee), ke === null ? pe = qe : ke.sibling = qe, ke = qe);
      return e && ye.forEach(function(cy) {
        return t(B, cy);
      }), Oe && Bl(B, Ee), pe;
    }
    function Ae(B, U, X, te) {
      if (typeof X == "object" && X !== null && X.type === ie && X.key === null && X.props.ref === void 0 && (X = X.props.children), typeof X == "object" && X !== null) {
        switch (X.$$typeof) {
          case K:
            e: {
              for (var pe = X.key; U !== null; ) {
                if (U.key === pe) {
                  if (pe = X.type, pe === ie) {
                    if (U.tag === 7) {
                      l(
                        B,
                        U.sibling
                      ), te = n(
                        U,
                        X.props.children
                      ), aa(te, X), te.return = B, B = te;
                      break e;
                    }
                  } else if (U.elementType === pe || typeof pe == "object" && pe !== null && pe.$$typeof === ge && Ya(pe) === U.type) {
                    l(
                      B,
                      U.sibling
                    ), te = n(U, X.props), aa(te, X), te.return = B, B = te;
                    break e;
                  }
                  l(B, U);
                  break;
                } else t(B, U);
                U = U.sibling;
              }
              X.type === ie ? (te = Ua(
                X.props.children,
                B.mode,
                te,
                X.key
              ), aa(te, X), te.return = B, B = te) : (te = Kr(
                X.type,
                X.key,
                X.props,
                null,
                B.mode,
                te
              ), aa(te, X), te.return = B, B = te);
            }
            return f(B);
          case F:
            e: {
              for (pe = X.key; U !== null; ) {
                if (U.key === pe)
                  if (U.tag === 4 && U.stateNode.containerInfo === X.containerInfo && U.stateNode.implementation === X.implementation) {
                    l(
                      B,
                      U.sibling
                    ), te = n(U, X.children || []), te.return = B, B = te;
                    break e;
                  } else {
                    l(B, U);
                    break;
                  }
                else t(B, U);
                U = U.sibling;
              }
              te = vc(X, B.mode, te), te.return = B, B = te;
            }
            return f(B);
          case ge:
            return X = Ya(X), Ae(
              B,
              U,
              X,
              te
            );
        }
        if (se(X))
          return fe(
            B,
            U,
            X,
            te
          );
        if (oe(X)) {
          if (pe = oe(X), typeof pe != "function") throw Error(c(150));
          return X = pe.call(X), ve(
            B,
            U,
            X,
            te
          );
        }
        if (typeof X.then == "function")
          return Ae(
            B,
            U,
            no(X),
            te
          );
        if (X.$$typeof === le)
          return Ae(
            B,
            U,
            eo(B, X),
            te
          );
        io(B, X);
      }
      return typeof X == "string" && X !== "" || typeof X == "number" || typeof X == "bigint" ? (X = "" + X, U !== null && U.tag === 6 ? (l(B, U.sibling), te = n(U, X), te.return = B, B = te) : (l(B, U), te = mc(X, B.mode, te), te.return = B, B = te), f(B)) : l(B, U);
    }
    return function(B, U, X, te) {
      try {
        Ai = 0;
        var pe = Ae(
          B,
          U,
          X,
          te
        );
        return Mn = null, pe;
      } catch (ye) {
        if (ye === _n || ye === lo) throw ye;
        var ke = Ct(29, ye, null, B.mode);
        return ke.lanes = te, ke.return = B, ke;
      }
    };
  }
  var $a = Dg(!0), Ug = Dg(!1), na = !1;
  function zc(e) {
    e.updateQueue = {
      baseState: e.memoizedState,
      firstBaseUpdate: null,
      lastBaseUpdate: null,
      shared: { pending: null, lanes: 0, hiddenCallbacks: null },
      callbacks: null
    };
  }
  function Nc(e, t) {
    e = e.updateQueue, t.updateQueue === e && (t.updateQueue = {
      baseState: e.baseState,
      firstBaseUpdate: e.firstBaseUpdate,
      lastBaseUpdate: e.lastBaseUpdate,
      shared: e.shared,
      callbacks: null
    });
  }
  function ia(e) {
    return { lane: e, tag: 0, payload: null, callback: null, next: null };
  }
  function ra(e, t, l) {
    var a = e.updateQueue;
    if (a === null) return null;
    if (a = a.shared, (Xe & 2) !== 0) {
      var n = a.pending;
      return n === null ? t.next = t : (t.next = n.next, n.next = t), a.pending = t, t = Zr(e), bg(e, null, l), t;
    }
    return Qr(e, a, t, l), Zr(e);
  }
  function Ci(e, t, l) {
    if (t = t.updateQueue, t !== null && (t = t.shared, (l & 4194048) !== 0)) {
      var a = t.lanes;
      a &= e.pendingLanes, l |= a, t.lanes = l, Sf(e, l);
    }
  }
  function jc(e, t) {
    var l = e.updateQueue, a = e.alternate;
    if (a !== null && (a = a.updateQueue, l === a)) {
      var n = null, i = null;
      if (l = l.firstBaseUpdate, l !== null) {
        do {
          var f = {
            lane: l.lane,
            tag: l.tag,
            payload: l.payload,
            callback: null,
            next: null
          };
          i === null ? n = i = f : i = i.next = f, l = l.next;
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
  var Ac = !1;
  function Ri() {
    if (Ac) {
      var e = Tn;
      if (e !== null) throw e;
    }
  }
  function Oi(e, t, l, a) {
    Ac = !1;
    var n = e.updateQueue;
    na = !1;
    var i = n.firstBaseUpdate, f = n.lastBaseUpdate, x = n.shared.pending;
    if (x !== null) {
      n.shared.pending = null;
      var z = x, q = z.next;
      z.next = null, f === null ? i = q : f.next = q, f = z;
      var Q = e.alternate;
      Q !== null && (Q = Q.updateQueue, x = Q.lastBaseUpdate, x !== f && (x === null ? Q.firstBaseUpdate = q : x.next = q, Q.lastBaseUpdate = z));
    }
    if (i !== null) {
      var ae = n.baseState;
      f = 0, Q = q = z = null, x = i;
      do {
        var L = x.lane & -536870913, $ = L !== x.lane;
        if ($ ? (Le & L) === L : (a & L) === L) {
          L !== 0 && L === qa && (Ac = !0), Q !== null && (Q = Q.next = {
            lane: 0,
            tag: x.tag,
            payload: x.payload,
            callback: null,
            next: null
          });
          e: {
            var fe = e, ve = x;
            L = t;
            var Ae = l;
            switch (ve.tag) {
              case 1:
                if (fe = ve.payload, typeof fe == "function") {
                  ae = fe.call(Ae, ae, L);
                  break e;
                }
                ae = fe;
                break e;
              case 3:
                fe.flags = fe.flags & -65537 | 128;
              case 0:
                if (fe = ve.payload, L = typeof fe == "function" ? fe.call(Ae, ae, L) : fe, L == null) break e;
                ae = _({}, ae, L);
                break e;
              case 2:
                na = !0;
            }
          }
          L = x.callback, L !== null && (e.flags |= 64, $ && (e.flags |= 8192), $ = n.callbacks, $ === null ? n.callbacks = [L] : $.push(L));
        } else
          $ = {
            lane: L,
            tag: x.tag,
            payload: x.payload,
            callback: x.callback,
            next: null
          }, Q === null ? (q = Q = $, z = ae) : Q = Q.next = $, f |= L;
        if (x = x.next, x === null) {
          if (x = n.shared.pending, x === null)
            break;
          $ = x, x = $.next, $.next = null, n.lastBaseUpdate = $, n.shared.pending = null;
        }
      } while (!0);
      Q === null && (z = ae), n.baseState = z, n.firstBaseUpdate = q, n.lastBaseUpdate = Q, i === null && (n.shared.lanes = 0), ga |= f, e.lanes = f, e.memoizedState = ae;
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
  var oa = de(null), ro = de(0);
  function kg(e, t) {
    e = Ql, Me(ro, e), Me(oa, t), Ql = e | t.baseLanes;
  }
  function Cc() {
    Me(ro, Ql), Me(oa, oa.current);
  }
  function Rc() {
    Ql = ro.current, Ne(oa), Ne(ro);
  }
  var yt = de(null), _t = null;
  function sa(e) {
    var t = e.alternate;
    Me(wt, wt.current & 1), Me(yt, e), _t === null && (t === null || oa.current !== null || t.memoizedState !== null) && (_t = e);
  }
  function Oc(e) {
    Me(wt, wt.current), Me(yt, e), _t === null && (_t = e);
  }
  function Bg(e) {
    e.tag === 22 ? (Me(wt, wt.current), Me(yt, e), _t === null && (_t = e)) : ca();
  }
  function ca() {
    Me(wt, wt.current), Me(yt, yt.current);
  }
  function $t(e) {
    Ne(yt), _t === e && (_t = null), Ne(wt);
  }
  var wt = de(0);
  function Di(e, t) {
    Me(yt, yt.current), Me(wt, t);
  }
  function Dc(e) {
    Ne(wt), Ne(yt), _t === e && (_t = null);
  }
  function oo(e) {
    for (var t = e; t !== null; ) {
      if (t.tag === 13) {
        var l = t.memoizedState;
        if (l !== null && (l = l.dehydrated, l === null || ld(l) || ad(l)))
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
  var Yl = 0, je = null, Ke = null, ct = null, so = !1, zn = !1, Va = !1, co = 0, Ui = 0, Nn = null, Ab = 0;
  function et() {
    throw Error(c(321));
  }
  function Uc(e, t) {
    if (t === null) return !1;
    for (var l = 0; l < t.length && l < e.length; l++)
      if (!Xt(e[l], t[l])) return !1;
    return !0;
  }
  function Hc(e, t, l, a, n, i) {
    return Yl = i, je = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, P.H = e === null || e.memoizedState === null ? Sh : Eh, Va = !1, i = l(a, n), Va = !1, zn && (i = Gg(
      t,
      l,
      a,
      n
    )), qg(e), i;
  }
  function qg(e) {
    P.H = vo;
    var t = Ke !== null && Ke.next !== null;
    if (Yl = 0, ct = Ke = je = null, so = !1, Ui = 0, Nn = null, t) throw Error(c(300));
    e === null || ut || (e = e.dependencies, e !== null && Pr(e) && (ut = !0));
  }
  function Gg(e, t, l, a) {
    je = e;
    var n = 0;
    do {
      if (zn && (Nn = null), Ui = 0, zn = !1, 25 <= n) throw Error(c(301));
      if (n += 1, ct = Ke = null, e.updateQueue != null) {
        var i = e.updateQueue;
        i.lastEffect = null, i.events = null, i.stores = null, i.memoCache != null && (i.memoCache.index = 0);
      }
      P.H = kb, i = t(l, a);
    } while (zn);
    return i;
  }
  function Cb() {
    var e = P.H, t = e.useState()[0];
    return t = typeof t.then == "function" ? Hi(t) : t, e = e.useState()[0], (Ke !== null ? Ke.memoizedState : null) !== e && (je.flags |= 1024), t;
  }
  function Lc() {
    var e = co !== 0;
    return co = 0, e;
  }
  function kc(e, t, l) {
    t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l;
  }
  function Bc(e) {
    if (so) {
      for (e = e.memoizedState; e !== null; ) {
        var t = e.queue;
        t !== null && (t.pending = null), e = e.next;
      }
      so = !1;
    }
    Yl = 0, ct = Ke = je = null, zn = !1, Ui = co = 0, Nn = null;
  }
  function zt() {
    var e = {
      memoizedState: null,
      baseState: null,
      baseQueue: null,
      queue: null,
      next: null
    };
    return ct === null ? je.memoizedState = ct = e : ct = ct.next = e, ct;
  }
  function it() {
    if (Ke === null) {
      var e = je.alternate;
      e = e !== null ? e.memoizedState : null;
    } else e = Ke.next;
    var t = ct === null ? je.memoizedState : ct.next;
    if (t !== null)
      ct = t, Ke = e;
    else {
      if (e === null)
        throw je.alternate === null ? Error(c(467)) : Error(c(310));
      Ke = e, e = {
        memoizedState: Ke.memoizedState,
        baseState: Ke.baseState,
        baseQueue: Ke.baseQueue,
        queue: Ke.queue,
        next: null
      }, ct === null ? je.memoizedState = ct = e : ct = ct.next = e;
    }
    return ct;
  }
  function uo() {
    return { lastEffect: null, events: null, stores: null, memoCache: null };
  }
  function Hi(e) {
    var t = Ui;
    return Ui += 1, Nn === null && (Nn = []), e = Cg(Nn, e, t), t = je, (ct === null ? t.memoizedState : ct.next) === null && (t = t.alternate, P.H = t === null || t.memoizedState === null ? Sh : Eh), e;
  }
  function fo(e) {
    if (e !== null && typeof e == "object") {
      if (typeof e.then == "function") return Hi(e);
      if (e.$$typeof === W) return;
      if (e.$$typeof === le) return xt(e);
    }
    throw Error(c(438, String(e)));
  }
  function qc(e) {
    var t = null, l = je.updateQueue;
    if (l !== null && (t = l.memoCache), t == null) {
      var a = je.alternate;
      a !== null && (a = a.updateQueue, a !== null && (a = a.memoCache, a != null && (t = {
        data: a.data.map(function(n) {
          return n.slice();
        }),
        index: 0
      })));
    }
    if (t == null && (t = { data: [], index: 0 }), l === null && (l = uo(), je.updateQueue = l), l.memoCache = t, l = t.data[t.index], l === void 0)
      for (l = t.data[t.index] = Array(e), a = 0; a < e; a++)
        l[a] = He;
    return t.index++, l;
  }
  function Xl(e, t) {
    return typeof t == "function" ? t(e) : t;
  }
  function go(e) {
    var t = it();
    return Gc(t, Ke, e);
  }
  function Gc(e, t, l) {
    var a = e.queue;
    if (a === null) throw Error(c(311));
    a.lastRenderedReducer = l;
    var n = e.baseQueue, i = a.pending;
    if (i !== null) {
      if (n !== null) {
        var f = n.next;
        n.next = i.next, i.next = f;
      }
      t.baseQueue = n = i, a.pending = null;
    }
    if (i = e.baseState, n === null) e.memoizedState = i;
    else {
      t = n.next;
      var x = f = null, z = null, q = t, Q = !1;
      do {
        var ae = q.lane & -536870913;
        if (ae !== q.lane ? (Le & ae) === ae : (Yl & ae) === ae) {
          var L = q.revertLane;
          if (L === 0)
            z !== null && (z = z.next = {
              lane: 0,
              revertLane: 0,
              gesture: null,
              action: q.action,
              hasEagerState: q.hasEagerState,
              eagerState: q.eagerState,
              next: null
            }), ae === qa && (Q = !0);
          else if ((Yl & L) === L) {
            q = q.next, L === qa && (Q = !0);
            continue;
          } else
            ae = {
              lane: 0,
              revertLane: q.revertLane,
              gesture: null,
              action: q.action,
              hasEagerState: q.hasEagerState,
              eagerState: q.eagerState,
              next: null
            }, z === null ? (x = z = ae, f = i) : z = z.next = ae, je.lanes |= L, ga |= L;
          ae = q.action, Va && l(i, ae), i = q.hasEagerState ? q.eagerState : l(i, ae);
        } else
          L = {
            lane: ae,
            revertLane: q.revertLane,
            gesture: q.gesture,
            action: q.action,
            hasEagerState: q.hasEagerState,
            eagerState: q.eagerState,
            next: null
          }, z === null ? (x = z = L, f = i) : z = z.next = L, je.lanes |= ae, ga |= ae;
        q = q.next;
      } while (q !== null && q !== t);
      if (z === null ? f = i : z.next = x, !Xt(i, e.memoizedState) && (ut = !0, Q && (l = Tn, l !== null)))
        throw l;
      e.memoizedState = i, e.baseState = f, e.baseQueue = z, a.lastRenderedState = i;
    }
    return n === null && (a.lanes = 0), [e.memoizedState, a.dispatch];
  }
  function Yc(e) {
    var t = it(), l = t.queue;
    if (l === null) throw Error(c(311));
    l.lastRenderedReducer = e;
    var a = l.dispatch, n = l.pending, i = t.memoizedState;
    if (n !== null) {
      l.pending = null;
      var f = n = n.next;
      do
        i = e(i, f.action), f = f.next;
      while (f !== n);
      Xt(i, t.memoizedState) || (ut = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), l.lastRenderedState = i;
    }
    return [i, a];
  }
  function Yg(e, t, l) {
    var a = je, n = it(), i = Oe;
    if (i) {
      if (l === void 0) throw Error(c(407));
      l = l();
    } else l = t();
    var f = !Xt(
      (Ke || n).memoizedState,
      l
    );
    if (f && (n.memoizedState = l, ut = !0), n = n.queue, Vc(Vg.bind(null, a, n, e), [
      e
    ]), e = n.getSnapshot !== t || f || ct !== null && (ct.memoizedState.tag & 1) !== 0, jn(
      e ? 9 : 8,
      { destroy: void 0 },
      $g.bind(null, a, n, l, t),
      null
    ), e) {
      if (a.flags |= 2048, Je === null) throw Error(c(349));
      i || (Yl & 127) !== 0 || Xg(a, t, l);
    }
    return l;
  }
  function Xg(e, t, l) {
    e.flags |= 16384, e = { getSnapshot: t, value: l }, t = je.updateQueue, t === null ? (t = uo(), je.updateQueue = t, t.stores = [e]) : (l = t.stores, l === null ? t.stores = [e] : l.push(e));
  }
  function $g(e, t, l, a) {
    t.value = l, t.getSnapshot = a, Qg(t) && Zg(e);
  }
  function Vg(e, t, l) {
    return l(function() {
      Qg(t) && Zg(e);
    });
  }
  function Qg(e) {
    var t = e.getSnapshot;
    e = e.value;
    try {
      var l = t();
      return !Xt(e, l);
    } catch {
      return !0;
    }
  }
  function Zg(e) {
    var t = Da(e, 2);
    t !== null && Ut(t, e, 2);
  }
  function Xc(e) {
    var t = zt();
    if (typeof e == "function") {
      var l = e;
      if (e = l(), Va) {
        Fl(!0);
        try {
          l();
        } finally {
          Fl(!1);
        }
      }
    }
    return t.memoizedState = t.baseState = e, t.queue = {
      pending: null,
      lanes: 0,
      dispatch: null,
      lastRenderedReducer: Xl,
      lastRenderedState: e
    }, t;
  }
  function Kg(e, t, l, a) {
    return e.baseState = l, Gc(
      e,
      Ke,
      typeof a == "function" ? a : Xl
    );
  }
  function Rb(e, t, l, a, n) {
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
        then: function(f) {
          i.listeners.push(f);
        }
      };
      P.T !== null ? l(!0) : i.isTransition = !1, a(i), l = t.pending, l === null ? (i.next = t.pending = i, Jg(t, i)) : (i.next = l.next, t.pending = l.next = i);
    }
  }
  function Jg(e, t) {
    var l = t.action, a = t.payload, n = e.state;
    if (t.isTransition) {
      var i = P.T, f = {};
      f.types = i !== null ? i.types : null, P.T = f;
      try {
        var x = l(n, a), z = P.S;
        z !== null && z(f, x), Fg(e, t, x);
      } catch (q) {
        $c(e, t, q);
      } finally {
        i !== null && f.types !== null && (i.types = f.types), P.T = i;
      }
    } else
      try {
        i = l(n, a), Fg(e, t, i);
      } catch (q) {
        $c(e, t, q);
      }
  }
  function Fg(e, t, l) {
    l !== null && typeof l == "object" && typeof l.then == "function" ? l.then(
      function(a) {
        Wg(e, t, a);
      },
      function(a) {
        return $c(e, t, a);
      }
    ) : Wg(e, t, l);
  }
  function Wg(e, t, l) {
    t.status = "fulfilled", t.value = l, Ig(t), e.state = l, t = e.pending, t !== null && (l = t.next, l === t ? e.pending = null : (l = l.next, t.next = l, Jg(e, l)));
  }
  function $c(e, t, l) {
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
          var a = je;
          if (Oe) {
            if (Fe) {
              t: {
                for (var n = Fe, i = nl; n.nodeType !== 8; ) {
                  if (!i) {
                    n = null;
                    break t;
                  }
                  if (n = rl(
                    n.nextSibling
                  ), n === null) {
                    n = null;
                    break t;
                  }
                }
                i = n.data, n = i === "F!" || i === "F" ? n : null;
              }
              if (n) {
                Fe = rl(
                  n.nextSibling
                ), a = n.data === "F!";
                break e;
              }
            }
            ta(a);
          }
          a = !1;
        }
        a && (t = l[0]);
      }
    }
    return l = zt(), l.memoizedState = l.baseState = t, a = {
      pending: null,
      lanes: 0,
      dispatch: null,
      lastRenderedReducer: Pg,
      lastRenderedState: t
    }, l.queue = a, l = xh.bind(
      null,
      je,
      a
    ), a.dispatch = l, a = Xc(!1), i = Fc.bind(
      null,
      je,
      !1,
      a.queue
    ), a = zt(), n = {
      state: t,
      dispatch: null,
      action: e,
      pending: null
    }, a.queue = n, l = Rb.bind(
      null,
      je,
      n,
      i,
      l
    ), n.dispatch = l, a.memoizedState = e, [t, l, !1];
  }
  function th(e) {
    var t = it();
    return lh(t, Ke, e);
  }
  function lh(e, t, l) {
    if (t = Gc(
      e,
      t,
      Pg
    )[0], e = go(Xl)[0], typeof t == "object" && t !== null && typeof t.then == "function")
      try {
        var a = Hi(t);
      } catch (f) {
        throw f === _n ? lo : f;
      }
    else a = t;
    t = it();
    var n = t.queue, i = n.dispatch;
    return l !== t.memoizedState && (je.flags |= 2048, jn(
      9,
      { destroy: void 0 },
      Ob.bind(null, n, l),
      null
    )), [a, i, e];
  }
  function Ob(e, t) {
    e.action = t;
  }
  function ah(e) {
    var t = it(), l = Ke;
    if (l !== null)
      return lh(t, l, e);
    it(), t = t.memoizedState, l = it();
    var a = l.queue.dispatch;
    return l.memoizedState = e, [t, a, !1];
  }
  function jn(e, t, l, a) {
    return e = { tag: e, create: l, deps: a, inst: t, next: null }, t = je.updateQueue, t === null && (t = uo(), je.updateQueue = t), l = t.lastEffect, l === null ? t.lastEffect = e.next = e : (a = l.next, l.next = e, e.next = a, t.lastEffect = e), e;
  }
  function nh() {
    return it().memoizedState;
  }
  function ho(e, t, l, a) {
    var n = zt();
    je.flags |= e, n.memoizedState = jn(
      1 | t,
      { destroy: void 0 },
      l,
      a === void 0 ? null : a
    );
  }
  function po(e, t, l, a) {
    var n = it();
    a = a === void 0 ? null : a;
    var i = n.memoizedState.inst;
    Ke !== null && a !== null && Uc(a, Ke.memoizedState.deps) ? n.memoizedState = jn(t, i, l, a) : (je.flags |= e, n.memoizedState = jn(
      1 | t,
      i,
      l,
      a
    ));
  }
  function ih(e, t) {
    ho(8390656, 8, e, t);
  }
  function Vc(e, t) {
    po(2048, 8, e, t);
  }
  function Db(e) {
    je.flags |= 4;
    var t = je.updateQueue;
    if (t === null)
      t = uo(), je.updateQueue = t, t.events = [e];
    else {
      var l = t.events;
      l === null ? t.events = [e] : l.push(e);
    }
  }
  function rh(e) {
    var t = it().memoizedState;
    return Db({ ref: t, nextImpl: e }), function() {
      if ((Xe & 2) !== 0) throw Error(c(440));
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
  function Qc() {
  }
  function dh(e, t) {
    var l = it();
    t = t === void 0 ? null : t;
    var a = l.memoizedState;
    return t !== null && Uc(t, a[1]) ? a[0] : (l.memoizedState = [e, t], e);
  }
  function fh(e, t) {
    var l = it();
    t = t === void 0 ? null : t;
    var a = l.memoizedState;
    if (t !== null && Uc(t, a[1]))
      return a[0];
    if (a = e(), Va) {
      Fl(!0);
      try {
        e();
      } finally {
        Fl(!1);
      }
    }
    return l.memoizedState = [a, t], a;
  }
  function Zc(e, t, l) {
    return l === void 0 || (Yl & 1073741824) !== 0 && (Le & 261930) === 0 ? e.memoizedState = t : (e.memoizedState = l, e = Sp(), je.lanes |= e, ga |= e, l);
  }
  function gh(e, t, l, a) {
    return Xt(l, t) ? l : oa.current !== null ? (e = Zc(e, l, a), Xt(e, t) || (ut = !0), e) : (Yl & 106) === 0 || (Yl & 1073741824) !== 0 && (Le & 261930) === 0 ? (ut = !0, e.memoizedState = l) : (e = Sp(), je.lanes |= e, ga |= e, t);
  }
  function hh(e, t, l, a, n) {
    var i = ce.p;
    ce.p = i !== 0 && 8 > i ? i : 8;
    var f = P.T, x = {};
    x.types = f !== null ? f.types : null, P.T = x, Fc(e, !1, t, l);
    try {
      var z = n(), q = P.S;
      if (q !== null && q(x, z), z !== null && typeof z == "object" && typeof z.then == "function") {
        var Q = jb(
          z,
          a
        );
        Li(
          e,
          t,
          Q,
          Kt(e)
        );
      } else
        Li(
          e,
          t,
          a,
          Kt(e)
        );
    } catch (ae) {
      Li(
        e,
        t,
        { then: function() {
        }, status: "rejected", reason: ae },
        Kt()
      );
    } finally {
      ce.p = i, f !== null && x.types !== null && (f.types = x.types), P.T = f;
    }
  }
  function Ub() {
  }
  function Kc(e, t, l, a) {
    if (e.tag !== 5) throw Error(c(476));
    var n = ph(e).queue;
    hh(
      e,
      n,
      t,
      Se,
      l === null ? Ub : function() {
        return mh(e), l(a);
      }
    );
  }
  function ph(e) {
    var t = e.memoizedState;
    if (t !== null) return t;
    t = {
      memoizedState: Se,
      baseState: Se,
      baseQueue: null,
      queue: {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: Xl,
        lastRenderedState: Se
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
        lastRenderedReducer: Xl,
        lastRenderedState: l
      },
      next: null
    }, e.memoizedState = t, e = e.alternate, e !== null && (e.memoizedState = t), t;
  }
  function mh(e) {
    var t = ph(e);
    t.next === null && (t = e.alternate.memoizedState), Li(
      e,
      t.next.queue,
      {},
      Kt()
    );
  }
  function Jc() {
    return xt(Kn);
  }
  function vh() {
    return it().memoizedState;
  }
  function bh() {
    return it().memoizedState;
  }
  function Hb(e) {
    for (var t = e.return; t !== null; ) {
      switch (t.tag) {
        case 24:
        case 3:
          var l = Kt();
          e = ia(l);
          var a = ra(t, e, l);
          a !== null && (Ut(a, t, l), Ci(a, t, l)), t = { cache: Ec() }, e.payload = t;
          return;
      }
      t = t.return;
    }
  }
  function Lb(e, t, l) {
    var a = Kt();
    l = {
      lane: a,
      revertLane: 0,
      gesture: null,
      action: l,
      hasEagerState: !1,
      eagerState: null,
      next: null
    }, mo(e) ? yh(t, l) : (l = hc(e, t, l, a), l !== null && (Ut(l, e, a), wh(l, t, a)));
  }
  function xh(e, t, l) {
    var a = Kt();
    Li(e, t, l, a);
  }
  function Li(e, t, l, a) {
    var n = {
      lane: a,
      revertLane: 0,
      gesture: null,
      action: l,
      hasEagerState: !1,
      eagerState: null,
      next: null
    };
    if (mo(e)) yh(t, n);
    else {
      var i = e.alternate;
      if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null))
        try {
          var f = t.lastRenderedState, x = i(f, l);
          if (n.hasEagerState = !0, n.eagerState = x, Xt(x, f))
            return Qr(e, t, n, 0), Je === null && Vr(), !1;
        } catch {
        }
      if (l = hc(e, t, n, a), l !== null)
        return Ut(l, e, a), wh(l, t, a), !0;
    }
    return !1;
  }
  function Fc(e, t, l, a) {
    if (a = {
      lane: 2,
      revertLane: qu(),
      gesture: null,
      action: a,
      hasEagerState: !1,
      eagerState: null,
      next: null
    }, mo(e)) {
      if (t) throw Error(c(479));
    } else
      t = hc(
        e,
        l,
        a,
        2
      ), t !== null && Ut(t, e, 2);
  }
  function mo(e) {
    var t = e.alternate;
    return e === je || t !== null && t === je;
  }
  function yh(e, t) {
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
    readContext: xt,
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
    readContext: xt,
    use: fo,
    useCallback: function(e, t) {
      return zt().memoizedState = [
        e,
        t === void 0 ? null : t
      ], e;
    },
    useContext: xt,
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
      var l = zt();
      t = t === void 0 ? null : t;
      var a = e();
      if (Va) {
        Fl(!0);
        try {
          e();
        } finally {
          Fl(!1);
        }
      }
      return l.memoizedState = [a, t], a;
    },
    useReducer: function(e, t, l) {
      var a = zt();
      if (l !== void 0) {
        var n = l(t);
        if (Va) {
          Fl(!0);
          try {
            l(t);
          } finally {
            Fl(!1);
          }
        }
      } else n = t;
      return a.memoizedState = a.baseState = n, e = {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: e,
        lastRenderedState: n
      }, a.queue = e, e = e.dispatch = Lb.bind(
        null,
        je,
        e
      ), [a.memoizedState, e];
    },
    useRef: function(e) {
      var t = zt();
      return e = { current: e }, t.memoizedState = e;
    },
    useState: function(e) {
      e = Xc(e);
      var t = e.queue, l = xh.bind(null, je, t);
      return t.dispatch = l, [e.memoizedState, l];
    },
    useDebugValue: Qc,
    useDeferredValue: function(e, t) {
      var l = zt();
      return Zc(l, e, t);
    },
    useTransition: function() {
      var e = Xc(!1);
      return e = hh.bind(
        null,
        je,
        e.queue,
        !0,
        !1
      ), zt().memoizedState = e, [!1, e];
    },
    useSyncExternalStore: function(e, t, l) {
      var a = je, n = zt();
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
      return n.queue = i, ih(Vg.bind(null, a, i, e), [
        e
      ]), a.flags |= 2048, jn(
        9,
        { destroy: void 0 },
        $g.bind(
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
      var e = zt(), t = Je.identifierPrefix;
      if (Oe) {
        var l = xl, a = bl;
        l = (a & ~(1 << 32 - Gt(a) - 1)).toString(32) + l, t = "_" + t + "R_" + l, l = co++, 0 < l && (t += "H" + l.toString(32)), t += "_";
      } else
        l = Ab++, t = "_" + t + "r_" + l.toString(32) + "_";
      return e.memoizedState = t;
    },
    useHostTransitionStatus: Jc,
    useFormState: eh,
    useActionState: eh,
    useOptimistic: function(e) {
      var t = zt();
      t.memoizedState = t.baseState = e;
      var l = {
        pending: null,
        lanes: 0,
        dispatch: null,
        lastRenderedReducer: null,
        lastRenderedState: null
      };
      return t.queue = l, t = Fc.bind(
        null,
        je,
        !0,
        l
      ), l.dispatch = t, [e, t];
    },
    useMemoCache: qc,
    useCacheRefresh: function() {
      return zt().memoizedState = Hb.bind(
        null,
        je
      );
    },
    useEffectEvent: function(e) {
      var t = zt(), l = { impl: e };
      return t.memoizedState = l, function() {
        if ((Xe & 2) !== 0)
          throw Error(c(440));
        return l.impl.apply(void 0, arguments);
      };
    }
  }, Eh = {
    readContext: xt,
    use: fo,
    useCallback: dh,
    useContext: xt,
    useEffect: Vc,
    useImperativeHandle: uh,
    useInsertionEffect: oh,
    useLayoutEffect: sh,
    useMemo: fh,
    useReducer: go,
    useRef: nh,
    useState: function() {
      return go(Xl);
    },
    useDebugValue: Qc,
    useDeferredValue: function(e, t) {
      var l = it();
      return gh(
        l,
        Ke.memoizedState,
        e,
        t
      );
    },
    useTransition: function() {
      var e = go(Xl)[0], t = it().memoizedState;
      return [
        typeof e == "boolean" ? e : Hi(e),
        t
      ];
    },
    useSyncExternalStore: Yg,
    useId: vh,
    useHostTransitionStatus: Jc,
    useFormState: th,
    useActionState: th,
    useOptimistic: function(e, t) {
      var l = it();
      return Kg(l, Ke, e, t);
    },
    useMemoCache: qc,
    useCacheRefresh: bh,
    useEffectEvent: rh
  }, kb = {
    readContext: xt,
    use: fo,
    useCallback: dh,
    useContext: xt,
    useEffect: Vc,
    useImperativeHandle: uh,
    useInsertionEffect: oh,
    useLayoutEffect: sh,
    useMemo: fh,
    useReducer: Yc,
    useRef: nh,
    useState: function() {
      return Yc(Xl);
    },
    useDebugValue: Qc,
    useDeferredValue: function(e, t) {
      var l = it();
      return Ke === null ? Zc(l, e, t) : gh(
        l,
        Ke.memoizedState,
        e,
        t
      );
    },
    useTransition: function() {
      var e = Yc(Xl)[0], t = it().memoizedState;
      return [
        typeof e == "boolean" ? e : Hi(e),
        t
      ];
    },
    useSyncExternalStore: Yg,
    useId: vh,
    useHostTransitionStatus: Jc,
    useFormState: ah,
    useActionState: ah,
    useOptimistic: function(e, t) {
      var l = it();
      return Ke !== null ? Kg(l, Ke, e, t) : (l.baseState = e, [e, l.queue.dispatch]);
    },
    useMemoCache: qc,
    useCacheRefresh: bh,
    useEffectEvent: rh
  };
  function Wc(e, t, l, a) {
    t = e.memoizedState, l = l(a, t), l = l == null ? t : _({}, t, l), e.memoizedState = l, e.lanes === 0 && (e.updateQueue.baseState = l);
  }
  var Ic = {
    enqueueSetState: function(e, t, l) {
      e = e._reactInternals;
      var a = Kt(), n = ia(a);
      n.payload = t, l != null && (n.callback = l), t = ra(e, n, a), t !== null && (Ut(t, e, a), Ci(t, e, a));
    },
    enqueueReplaceState: function(e, t, l) {
      e = e._reactInternals;
      var a = Kt(), n = ia(a);
      n.tag = 1, n.payload = t, l != null && (n.callback = l), t = ra(e, n, a), t !== null && (Ut(t, e, a), Ci(t, e, a));
    },
    enqueueForceUpdate: function(e, t) {
      e = e._reactInternals;
      var l = Kt(), a = ia(l);
      a.tag = 2, t != null && (a.callback = t), t = ra(e, a, l), t !== null && (Ut(t, e, l), Ci(t, e, l));
    }
  };
  function Th(e, t, l, a, n, i, f) {
    return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(a, i, f) : t.prototype && t.prototype.isPureReactComponent ? !Ei(l, a) || !Ei(n, i) : !0;
  }
  function _h(e, t, l, a) {
    e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(l, a), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(l, a), t.state !== e && Ic.enqueueReplaceState(t, t.state, null);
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
    $r(e);
  }
  function zh(e) {
    console.error(e);
  }
  function Nh(e) {
    $r(e);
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
  function jh(e, t, l) {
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
  function Pc(e, t, l) {
    return l = ia(l), l.tag = 3, l.payload = { element: null }, l.callback = function() {
      bo(e, t);
    }, l;
  }
  function Ah(e) {
    return e = ia(e), e.tag = 3, e;
  }
  function Ch(e, t, l, a) {
    var n = l.type.getDerivedStateFromError;
    if (typeof n == "function") {
      var i = a.value;
      e.payload = function() {
        return n(i);
      }, e.callback = function() {
        jh(t, l, a);
      };
    }
    var f = l.stateNode;
    f !== null && typeof f.componentDidCatch == "function" && (e.callback = function() {
      jh(t, l, a), typeof n != "function" && (ha === null ? ha = /* @__PURE__ */ new Set([this]) : ha.add(this));
      var x = a.stack;
      this.componentDidCatch(a.value, {
        componentStack: x !== null ? x : ""
      });
    });
  }
  function Bb(e, t, l, a, n) {
    if (l.flags |= 32768, a !== null && typeof a == "object" && typeof a.then == "function") {
      if (t = l.alternate, t !== null && ka(
        t,
        l,
        n,
        !0
      ), l = yt.current, l !== null) {
        switch (l.tag) {
          case 31:
          case 13:
          case 19:
            return _t === null ? Bo() : l.alternate === null && tt === 0 && (tt = 3), l.flags &= -257, l.flags |= 65536, l.lanes = n, a === ao ? l.flags |= 16384 : (t = l.updateQueue, t === null ? l.updateQueue = /* @__PURE__ */ new Set([a]) : t.add(a), Lu(e, a, n)), !1;
          case 22:
            return l.flags |= 65536, a === ao ? l.flags |= 16384 : (t = l.updateQueue, t === null ? (t = {
              transitions: null,
              markerInstances: null,
              retryQueue: /* @__PURE__ */ new Set([a])
            }, l.updateQueue = t) : (l = t.retryQueue, l === null ? t.retryQueue = /* @__PURE__ */ new Set([a]) : l.add(a)), Lu(e, a, n)), !1;
        }
        throw Error(c(435, l.tag));
      }
      return Lu(e, a, n), Bo(), !1;
    }
    if (Oe)
      return t = yt.current, t !== null ? ((t.flags & 65536) === 0 && (t.flags |= 256), t.flags |= 65536, t.lanes = n, a !== xc && (e = Error(c(422), { cause: a }), Mi(tl(e, l)))) : (a !== xc && (t = Error(c(423), {
        cause: a
      }), Mi(
        tl(t, l)
      )), e = e.current.alternate, e.flags |= 65536, n &= -n, e.lanes |= n, a = tl(a, l), n = Pc(
        e.stateNode,
        a,
        n
      ), jc(e, n), tt !== 4 && (tt = 2)), !1;
    var i = Error(c(520), { cause: a });
    if (i = tl(i, l), Vi === null ? Vi = [i] : Vi.push(i), tt !== 4 && (tt = 2), t === null) return !0;
    a = tl(a, l), l = t;
    do {
      switch (l.tag) {
        case 3:
          return l.flags |= 65536, e = n & -n, l.lanes |= e, e = Pc(l.stateNode, a, e), jc(l, e), !1;
        case 1:
          if (t = l.type, i = l.stateNode, (l.flags & 128) === 0 && (typeof t.getDerivedStateFromError == "function" || i !== null && typeof i.componentDidCatch == "function" && (ha === null || !ha.has(i))))
            return l.flags |= 65536, n &= -n, l.lanes |= n, n = Ah(n), Ch(
              n,
              e,
              l,
              a
            ), jc(l, n), !1;
          break;
        case 22:
          if (l.memoizedState !== null)
            return l.flags |= 65536, !1;
      }
      l = l.return;
    } while (l !== null);
    return !1;
  }
  var eu = Error(c(461)), ut = !1;
  function ft(e, t, l, a) {
    t.child = e === null ? Ug(t, null, l, a) : $a(
      t,
      e.child,
      l,
      a
    );
  }
  function Rh(e, t, l, a, n) {
    l = l.render;
    var i = t.ref;
    if ("ref" in a) {
      var f = {};
      for (var x in a)
        x !== "ref" && (f[x] = a[x]);
    } else f = a;
    return Ba(t), a = Hc(
      e,
      t,
      l,
      f,
      i,
      n
    ), x = Lc(), e !== null && !ut ? (kc(e, t, n), $l(e, t, n)) : (Oe && x && Fr(t), t.flags |= 1, ft(e, t, a, n), t.child);
  }
  function Oh(e, t, l, a, n) {
    if (e === null) {
      var i = l.type;
      return typeof i == "function" && !pc(i) && i.defaultProps === void 0 && l.compare === null ? (t.tag = 15, t.type = i, Dh(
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
    if (i = e.child, !su(e, n)) {
      var f = i.memoizedProps;
      if (l = l.compare, l = l !== null ? l : Ei, l(f, a) && e.ref === t.ref)
        return $l(e, t, n);
    }
    return t.flags |= 1, e = kl(i, a), e.ref = t.ref, e.return = t, t.child = e;
  }
  function Dh(e, t, l, a, n) {
    if (e !== null) {
      var i = e.memoizedProps;
      if (Ei(i, a) && e.ref === t.ref)
        if (ut = !1, t.pendingProps = a = i, su(e, n))
          (e.flags & 131072) !== 0 && (ut = !0);
        else
          return t.lanes = e.lanes, $l(e, t, n);
    }
    return tu(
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
        ), i !== null ? kg(t, i) : Cc(), Bg(t);
      else
        return a = t.lanes = 536870912, Hh(
          e,
          t,
          i !== null ? i.baseLanes | l : l,
          l,
          a
        );
    } else
      i !== null ? (to(t, i.cachePool), kg(t, i), ca(), t.memoizedState = null) : (e !== null && to(t, null), Cc(), ca());
    return ft(e, t, n, l), t.child;
  }
  function ki(e, t) {
    return e !== null && e.tag === 22 || t.stateNode !== null || (t.stateNode = {
      _visibility: 1,
      _pendingMarkers: null,
      _retryCache: null,
      _transitions: null
    }), t.sibling;
  }
  function Hh(e, t, l, a, n) {
    var i = _c();
    return i = i === null ? null : { parent: st._currentValue, pool: i }, t.memoizedState = {
      baseLanes: l,
      cachePool: i
    }, e !== null && to(t, null), Cc(), Bg(t), e !== null && ka(e, t, a, !0), t.childLanes = n, null;
  }
  function xo(e, t) {
    return t = yo(
      { mode: t.mode, children: t.children },
      e.mode
    ), t.ref = e.ref, e.child = t, t.return = e, t;
  }
  function Lh(e, t, l) {
    return $a(t, e.child, null, l), e = xo(t, t.pendingProps), e.flags |= 2, $t(t), t.memoizedState = null, e;
  }
  function qb(e, t, l) {
    var a = t.pendingProps, n = (t.flags & 128) !== 0;
    if (t.flags &= -129, e === null) {
      if (Oe) {
        if (a.mode === "hidden")
          return e = xo(t, a), t.lanes = 536870912, e.memoizedState = { baseLanes: 0, cachePool: null }, ki(null, e);
        if (Oc(t), (e = Fe) ? (e = c0(
          e,
          nl
        ), e = e !== null && e.data === "&" ? e : null, e !== null && (t.memoizedState = {
          dehydrated: e,
          treeContext: Pl !== null ? { id: bl, overflow: xl } : null,
          retryLane: 536870912,
          hydrationErrors: null
        }, l = yg(e), l.return = t, t.child = l, ht = t, Fe = null)) : e = null, e === null) throw ta(t);
        return t.lanes = 536870912, null;
      }
      return xo(t, a);
    }
    var i = e.memoizedState;
    if (i !== null) {
      var f = i.dehydrated;
      if (Oc(t), n)
        if (t.flags & 256)
          t.flags &= -257, t = Lh(
            e,
            t,
            l
          );
        else if (t.memoizedState !== null)
          t.child = e.child, t.flags |= 128, t = null;
        else throw Error(c(558));
      else if (ut || ka(e, t, l, !1), n = (l & e.childLanes) !== 0, ut || n) {
        if (oa.current === null) {
          if (a = Je, a !== null && (f = Ef(a, l), f !== 0 && f !== i.retryLane))
            throw i.retryLane = f, Da(e, f), Ut(a, e, f), eu;
          Bo();
        }
        t = Lh(
          e,
          t,
          l
        );
      } else
        e = i.treeContext, Fe = rl(f.nextSibling), ht = t, Oe = !0, ea = null, nl = !1, e !== null && Eg(t, e), t = xo(t, a), t.flags |= 134221824;
      return t;
    }
    return e = kl(e.child, {
      mode: a.mode,
      children: a.children
    }), e.ref = t.ref, t.child = e, e.return = t, e;
  }
  function An(e, t) {
    var l = t.ref;
    if (l === null)
      e !== null && e.ref !== null && (t.flags |= 4194816);
    else {
      if (typeof l != "function" && typeof l != "object")
        throw Error(c(284));
      (e === null || e.ref !== l) && (t.flags |= 4194816);
    }
  }
  function tu(e, t, l, a, n) {
    return Ba(t), l = Hc(
      e,
      t,
      l,
      a,
      void 0,
      n
    ), a = Lc(), e !== null && !ut ? (kc(e, t, n), $l(e, t, n)) : (Oe && a && Fr(t), t.flags |= 1, ft(e, t, l, n), t.child);
  }
  function kh(e, t, l, a, n, i) {
    return Ba(t), t.updateQueue = null, l = Gg(
      t,
      a,
      l,
      n
    ), qg(e), a = Lc(), e !== null && !ut ? (kc(e, t, i), $l(e, t, i)) : (Oe && a && Fr(t), t.flags |= 1, ft(e, t, l, i), t.child);
  }
  function Bh(e, t, l, a, n) {
    if (Ba(t), t.stateNode === null) {
      var i = yn, f = l.contextType;
      typeof f == "object" && f !== null && (i = xt(f)), i = new l(a, i), t.memoizedState = i.state !== null && i.state !== void 0 ? i.state : null, i.updater = Ic, t.stateNode = i, i._reactInternals = t, i = t.stateNode, i.props = a, i.state = t.memoizedState, i.refs = {}, zc(t), f = l.contextType, i.context = typeof f == "object" && f !== null ? xt(f) : yn, i.state = t.memoizedState, f = l.getDerivedStateFromProps, typeof f == "function" && (Wc(
        t,
        l,
        f,
        a
      ), i.state = t.memoizedState), typeof l.getDerivedStateFromProps == "function" || typeof i.getSnapshotBeforeUpdate == "function" || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (f = i.state, typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount(), f !== i.state && Ic.enqueueReplaceState(i, i.state, null), Oi(t, a, i, n), Ri(), i.state = t.memoizedState), typeof i.componentDidMount == "function" && (t.flags |= 4194308), a = !0;
    } else if (e === null) {
      i = t.stateNode;
      var x = t.memoizedProps, z = Qa(l, x);
      i.props = z;
      var q = i.context, Q = l.contextType;
      f = yn, typeof Q == "object" && Q !== null && (f = xt(Q));
      var ae = l.getDerivedStateFromProps;
      Q = typeof ae == "function" || typeof i.getSnapshotBeforeUpdate == "function", x = t.pendingProps !== x, Q || typeof i.UNSAFE_componentWillReceiveProps != "function" && typeof i.componentWillReceiveProps != "function" || (x || q !== f) && _h(
        t,
        i,
        a,
        f
      ), na = !1;
      var L = t.memoizedState;
      i.state = L, Oi(t, a, i, n), Ri(), q = t.memoizedState, x || L !== q || na ? (typeof ae == "function" && (Wc(
        t,
        l,
        ae,
        a
      ), q = t.memoizedState), (z = na || Th(
        t,
        l,
        z,
        a,
        L,
        q,
        f
      )) ? (Q || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount()), typeof i.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof i.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = a, t.memoizedState = q), i.props = a, i.state = q, i.context = f, a = z) : (typeof i.componentDidMount == "function" && (t.flags |= 4194308), a = !1);
    } else {
      i = t.stateNode, Nc(e, t), f = t.memoizedProps, Q = Qa(l, f), i.props = Q, ae = t.pendingProps, L = i.context, q = l.contextType, z = yn, typeof q == "object" && q !== null && (z = xt(q)), x = l.getDerivedStateFromProps, (q = typeof x == "function" || typeof i.getSnapshotBeforeUpdate == "function") || typeof i.UNSAFE_componentWillReceiveProps != "function" && typeof i.componentWillReceiveProps != "function" || (f !== ae || L !== z) && _h(
        t,
        i,
        a,
        z
      ), na = !1, L = t.memoizedState, i.state = L, Oi(t, a, i, n), Ri();
      var $ = t.memoizedState;
      f !== ae || L !== $ || na || e !== null && e.dependencies !== null && Pr(e.dependencies) ? (typeof x == "function" && (Wc(
        t,
        l,
        x,
        a
      ), $ = t.memoizedState), (Q = na || Th(
        t,
        l,
        Q,
        a,
        L,
        $,
        z
      ) || e !== null && e.dependencies !== null && Pr(e.dependencies)) ? (q || typeof i.UNSAFE_componentWillUpdate != "function" && typeof i.componentWillUpdate != "function" || (typeof i.componentWillUpdate == "function" && i.componentWillUpdate(a, $, z), typeof i.UNSAFE_componentWillUpdate == "function" && i.UNSAFE_componentWillUpdate(
        a,
        $,
        z
      )), typeof i.componentDidUpdate == "function" && (t.flags |= 4), typeof i.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof i.componentDidUpdate != "function" || f === e.memoizedProps && L === e.memoizedState || (t.flags |= 4), typeof i.getSnapshotBeforeUpdate != "function" || f === e.memoizedProps && L === e.memoizedState || (t.flags |= 1024), t.memoizedProps = a, t.memoizedState = $), i.props = a, i.state = $, i.context = z, a = Q) : (typeof i.componentDidUpdate != "function" || f === e.memoizedProps && L === e.memoizedState || (t.flags |= 4), typeof i.getSnapshotBeforeUpdate != "function" || f === e.memoizedProps && L === e.memoizedState || (t.flags |= 1024), a = !1);
    }
    return i = a, An(e, t), a = (t.flags & 128) !== 0, i || a ? (i = t.stateNode, l = a && typeof l.getDerivedStateFromError != "function" ? null : i.render(), t.flags |= 1, e !== null && a ? (t.child = $a(
      t,
      e.child,
      null,
      n
    ), t.child = $a(
      t,
      null,
      l,
      n
    )) : ft(e, t, l, n), t.memoizedState = i.state, e = t.child) : e = $l(
      e,
      t,
      n
    ), e;
  }
  function qh(e, t, l, a) {
    return Ha(), t.flags |= 256, ft(e, t, l, a), t.child;
  }
  var lu = {
    dehydrated: null,
    treeContext: null,
    retryLane: 0,
    hydrationErrors: null
  };
  function au(e) {
    return { baseLanes: e, cachePool: jg() };
  }
  function nu(e, t, l) {
    return e = e !== null ? e.childLanes & ~l : 0, t && (e |= Zt), e;
  }
  function Gh(e, t, l) {
    var a = t.pendingProps, n = !1, i = (t.flags & 128) !== 0, f;
    if ((f = i) || (f = e !== null && e.memoizedState === null ? !1 : (wt.current & 2) !== 0), f && (n = !0, t.flags &= -129), f = (t.flags & 32) !== 0, t.flags &= -33, e === null) {
      if (Oe) {
        if (n ? sa(t) : ca(), (e = Fe) ? (e = c0(
          e,
          nl
        ), e = e !== null && e.data !== "&" ? e : null, e !== null && (t.memoizedState = {
          dehydrated: e,
          treeContext: Pl !== null ? { id: bl, overflow: xl } : null,
          retryLane: 536870912,
          hydrationErrors: null
        }, l = yg(e), l.return = t, t.child = l, ht = t, Fe = null)) : e = null, e === null) throw ta(t);
        return ad(e) ? t.lanes = 32 : t.lanes = 536870912, null;
      }
      return i = a.children, a = a.fallback, n ? (ca(), n = t.mode, i = yo(
        { mode: "hidden", children: i },
        n
      ), a = Ua(
        a,
        n,
        l,
        null
      ), i.return = t, a.return = t, i.sibling = a, t.child = i, a = t.child, a.memoizedState = au(l), a.childLanes = nu(
        e,
        f,
        l
      ), t.memoizedState = lu, ki(null, a)) : (sa(t), iu(t, i));
    }
    var x = e.memoizedState;
    if (x !== null) {
      var z = x.dehydrated;
      if (z !== null)
        return Gb(
          e,
          t,
          i,
          f,
          a,
          z,
          x,
          l
        );
    }
    return n ? (ca(), n = a.fallback, i = t.mode, x = e.child, z = x.sibling, a = kl(x, {
      mode: "hidden",
      children: a.children
    }), a.subtreeFlags = x.subtreeFlags & 1206910976, z !== null ? n = kl(z, n) : (n = Ua(
      n,
      i,
      l,
      null
    ), n.flags |= 2), n.return = t, a.return = t, a.sibling = n, t.child = a, ki(null, a), a = t.child, n = e.child.memoizedState, n === null ? n = au(l) : (i = n.cachePool, i !== null ? (x = st._currentValue, i = i.parent !== x ? { parent: x, pool: x } : i) : i = jg(), n = {
      baseLanes: n.baseLanes | l,
      cachePool: i
    }), a.memoizedState = n, a.childLanes = nu(
      e,
      f,
      l
    ), t.memoizedState = lu, ki(e.child, a)) : (sa(t), l = e.child, e = l.sibling, l = kl(l, {
      mode: "visible",
      children: a.children
    }), l.return = t, l.sibling = null, e !== null && (f = t.deletions, f === null ? (t.deletions = [e], t.flags |= 16) : f.push(e)), t.child = l, t.memoizedState = null, l);
  }
  function iu(e, t) {
    return t = yo(
      { mode: "visible", children: t },
      e.mode
    ), t.return = e, e.child = t;
  }
  function yo(e, t) {
    return e = Ct(22, e, null, t), e.lanes = 0, e;
  }
  function wo(e, t, l) {
    return $a(t, e.child, null, l), e = iu(
      t,
      t.pendingProps.children
    ), e.flags |= 2, t.memoizedState = null, e;
  }
  function Gb(e, t, l, a, n, i, f, x) {
    if (l)
      return t.flags & 256 ? (sa(t), t.flags &= -257, wo(
        e,
        t,
        x
      )) : t.memoizedState !== null ? (ca(), t.child = e.child, t.flags |= 128, null) : (ca(), i = n.fallback, f = t.mode, n = yo(
        { mode: "visible", children: n.children },
        f
      ), i = Ua(
        i,
        f,
        x,
        null
      ), i.flags |= 2, n.return = t, i.return = t, n.sibling = i, t.child = n, $a(t, e.child, null, x), n = t.child, n.memoizedState = au(x), n.childLanes = nu(
        e,
        a,
        x
      ), t.memoizedState = lu, ki(null, n));
    if (sa(t), ad(i)) {
      if (a = i.nextSibling && i.nextSibling.dataset, a) var z = a.dgst;
      return a = z, a !== "" && (n = Error(c(419)), n.stack = "", n.digest = a, Mi({ value: n, source: null, stack: null })), wo(
        e,
        t,
        x
      );
    }
    if (ut || ka(e, t, x, !1), a = (x & e.childLanes) !== 0, ut || a) {
      if (oa.current !== null)
        return wo(
          e,
          t,
          x
        );
      if (a = Je, a !== null && (n = Ef(
        a,
        x
      ), n !== 0 && n !== f.retryLane))
        throw f.retryLane = n, Da(e, n), Ut(a, e, n), eu;
      return ld(i) || Bo(), wo(
        e,
        t,
        x
      );
    }
    return ld(i) ? (t.flags |= 192, t.child = e.child, null) : (e = f.treeContext, Fe = rl(i.nextSibling), ht = t, Oe = !0, ea = null, nl = !1, e !== null && Eg(t, e), t = iu(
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
    var f = e.memoizedState;
    f === null ? e.memoizedState = {
      isBackwards: t,
      rendering: null,
      renderingStartTime: 0,
      last: a,
      tail: l,
      tailMode: n,
      treeForkCount: i
    } : (f.isBackwards = t, f.rendering = null, f.renderingStartTime = 0, f.last = a, f.tail = l, f.tailMode = n, f.treeForkCount = i);
  }
  function ru(e) {
    var t = e.child;
    for (e.child = null; t !== null; ) {
      var l = t.sibling;
      t.sibling = e.child, e.child = t, t = l;
    }
  }
  function ou(e, t, l) {
    var a = t.pendingProps, n = a.revealOrder, i = a.tail;
    a = a.children;
    var f = wt.current;
    if (t.flags & 128)
      return Di(t, f), null;
    var x = (f & 2) !== 0;
    if (x ? (f = f & 1 | 2, t.flags |= 128) : f &= 1, Di(t, f), n === "backwards" && e !== null ? (ru(e), ft(e, t, a, l), ru(e)) : ft(e, t, a, l), a = Oe ? _i : 0, !x && e !== null && (e.flags & 128) !== 0)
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
        l = Xh(t.child), l === null ? (n = t.child, t.child = null) : (n = l.sibling, l.sibling = null, ru(t)), So(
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
  function $h(e, t, l) {
    var a = t.pendingProps;
    return la(t, t.type, a.value), ft(e, t, a.children, l), t.child;
  }
  function $l(e, t, l) {
    if (e !== null && (t.dependencies = e.dependencies), ga |= t.lanes, (l & t.childLanes) === 0)
      if (e !== null) {
        if (ka(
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
      for (e = t.child, l = kl(e, e.pendingProps), t.child = l, l.return = t; e.sibling !== null; )
        e = e.sibling, l = l.sibling = kl(e, e.pendingProps), l.return = t;
      l.sibling = null;
    }
    return t.child;
  }
  function su(e, t) {
    return (e.lanes & t) !== 0 ? !0 : (e = e.dependencies, !!(e !== null && Pr(e)));
  }
  function Yb(e, t, l) {
    switch (t.tag) {
      case 3:
        nt(t, t.stateNode.containerInfo), la(t, st, e.memoizedState.cache), Ha();
        break;
      case 27:
      case 5:
        Lt(t);
        break;
      case 4:
        nt(t, t.stateNode.containerInfo);
        break;
      case 10:
        la(
          t,
          t.type,
          t.memoizedProps.value
        );
        break;
      case 31:
        if (t.memoizedState !== null)
          return t.flags |= 128, Oc(t), null;
        break;
      case 13:
        var a = t.memoizedState;
        if (a !== null) {
          if (a.dehydrated !== null)
            return sa(t), t.flags |= 128, null;
          a = ka(
            e,
            t,
            l,
            !1
          );
          var n = t.child.childLanes;
          return a || (l & n) !== 0 ? Gh(e, t, l) : (sa(t), e = $l(
            e,
            t,
            l
          ), e !== null ? e.sibling : null);
        }
        sa(t);
        break;
      case 19:
        if (t.flags & 128)
          return ou(
            e,
            t,
            l
          );
        if (n = (e.flags & 128) !== 0, a = (l & t.childLanes) !== 0, a || (ka(
          e,
          t,
          l,
          !1
        ), a = (l & t.childLanes) !== 0), n) {
          if (a)
            return ou(
              e,
              t,
              l
            );
          t.flags |= 128;
        }
        if (n = t.memoizedState, n !== null && (n.rendering = null, n.tail = null, n.lastEffect = null), Di(t, wt.current), a) break;
        return null;
      case 22:
        return t.lanes = 0, Uh(
          e,
          t,
          l,
          t.pendingProps
        );
      case 24:
        la(t, st, e.memoizedState.cache);
    }
    return $l(e, t, l);
  }
  function Vh(e, t, l) {
    if (e !== null)
      if (e.memoizedProps !== t.pendingProps)
        ut = !0;
      else {
        if (!su(e, l) && (t.flags & 128) === 0)
          return ut = !1, Yb(
            e,
            t,
            l
          );
        ut = (e.flags & 131072) !== 0;
      }
    else
      ut = !1, Oe && (t.flags & 1048576) !== 0 && Sg(t, _i, t.index);
    switch (t.lanes = 0, t.tag) {
      case 16:
        e: {
          var a = t.pendingProps;
          if (e = Ya(t.elementType), t.type = e, typeof e == "function")
            pc(e) ? (a = Qa(e, a), t.tag = 1, t = Bh(
              null,
              t,
              e,
              a,
              l
            )) : (t.tag = 0, t = tu(
              null,
              t,
              e,
              a,
              l
            ));
          else {
            if (e != null) {
              var n = e.$$typeof;
              if (n === I) {
                t.tag = 11, t = Rh(
                  null,
                  t,
                  e,
                  a,
                  l
                );
                break e;
              } else if (n === V) {
                t.tag = 14, t = Oh(
                  null,
                  t,
                  e,
                  a,
                  l
                );
                break e;
              } else if (n === le) {
                t.tag = 10, t.type = e, t = $h(
                  null,
                  t,
                  l
                );
                break e;
              }
            }
            throw t = Z(e) || e, Error(c(306, t, ""));
          }
        }
        return t;
      case 0:
        return tu(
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
        ), Bh(
          e,
          t,
          a,
          n,
          l
        );
      case 3:
        e: {
          if (nt(
            t,
            t.stateNode.containerInfo
          ), e === null) throw Error(c(387));
          a = t.pendingProps;
          var i = t.memoizedState;
          n = i.element, Nc(e, t), Oi(t, a, null, l);
          var f = t.memoizedState;
          if (a = f.cache, la(t, st, a), a !== i.cache && Sc(
            t,
            [st],
            l,
            !0
          ), Ri(), a = f.element, i.isDehydrated)
            if (i = {
              element: a,
              isDehydrated: !1,
              cache: f.cache
            }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
              t = qh(
                e,
                t,
                a,
                l
              );
              break e;
            } else if (a !== n) {
              n = tl(
                Error(c(424)),
                t
              ), Mi(n), t = qh(
                e,
                t,
                a,
                l
              );
              break e;
            } else
              for (e = t.stateNode.containerInfo, e.nodeType === 9 ? e = e.body : e = e.nodeName === "HTML" ? e.ownerDocument.body : e, Fe = rl(e.firstChild), ht = t, Oe = !0, ea = null, nl = !0, l = Ug(
                t,
                null,
                a,
                l
              ), t.child = l; l; )
                l.flags = l.flags & -3 | 134221824, l = l.sibling;
          else {
            if (Ha(), a === n) {
              t = $l(
                e,
                t,
                l
              );
              break e;
            }
            ft(e, t, a, l);
          }
          t = t.child;
        }
        return t;
      case 26:
        return An(e, t), e === null ? (l = m0(
          t.type,
          null,
          t.pendingProps,
          null
        )) ? t.memoizedState = l : Oe || (t.stateNode = Jp(
          t.type,
          t.pendingProps,
          ze.current,
          t
        )) : t.memoizedState = m0(
          t.type,
          e.memoizedProps,
          t.pendingProps,
          e.memoizedState
        ), null;
      case 27:
        return Lt(t), e === null && Oe && (a = t.stateNode = f0(
          t.type,
          t.pendingProps,
          ze.current
        ), ht = t, nl = !0, n = Fe, va(t.type) ? (nd = n, Fe = rl(a.firstChild)) : Fe = n), ft(
          e,
          t,
          t.pendingProps.children,
          l
        ), An(e, t), e === null && (t.flags |= 4194304), t.child;
      case 5:
        return e === null && Oe && ((n = a = Fe) && (a = Hx(
          a,
          t.type,
          t.pendingProps,
          nl
        ), a !== null ? (t.stateNode = a, ht = t, Fe = rl(a.firstChild), nl = !1, n = !0) : n = !1), n || ta(t)), Lt(t), n = t.type, i = t.pendingProps, f = e !== null ? e.memoizedProps : null, a = i.children, Ju(n, i) ? a = null : f !== null && Ju(n, f) && (t.flags |= 32), t.memoizedState !== null && (n = Hc(
          e,
          t,
          Cb,
          null,
          null,
          l
        ), Kn._currentValue = n), An(e, t), ft(e, t, a, l), t.child;
      case 6:
        return e === null && Oe && ((e = l = Fe) && (l = Lx(
          l,
          t.pendingProps,
          nl
        ), l !== null ? (t.stateNode = l, ht = t, Fe = null, e = !0) : e = !1), e || ta(t)), null;
      case 13:
        return Gh(e, t, l);
      case 4:
        return nt(
          t,
          t.stateNode.containerInfo
        ), a = t.pendingProps, e === null ? t.child = $a(
          t,
          null,
          a,
          l
        ) : ft(e, t, a, l), t.child;
      case 11:
        return Rh(
          e,
          t,
          t.type,
          t.pendingProps,
          l
        );
      case 7:
        return a = t.pendingProps, An(e, t), ft(e, t, a, l), t.child;
      case 8:
        return ft(
          e,
          t,
          t.pendingProps.children,
          l
        ), t.child;
      case 12:
        return ft(
          e,
          t,
          t.pendingProps.children,
          l
        ), t.child;
      case 10:
        return $h(e, t, l);
      case 9:
        return n = t.type._context, a = t.pendingProps.children, Ba(t), n = xt(n), a = a(n), t.flags |= 1, ft(e, t, a, l), t.child;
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
        return ou(e, t, l);
      case 31:
        return qb(e, t, l);
      case 22:
        return Uh(
          e,
          t,
          l,
          t.pendingProps
        );
      case 24:
        return Ba(t), a = xt(st), e === null ? (n = _c(), n === null && (n = Je, i = Ec(), n.pooledCache = i, i.refCount++, i !== null && (n.pooledCacheLanes |= l), n = i), t.memoizedState = { parent: a, cache: n }, zc(t), la(t, st, n)) : ((e.lanes & l) !== 0 && (Nc(e, t), Oi(t, null, null, l), Ri()), n = e.memoizedState, i = t.memoizedState, n.parent !== a ? (n = { parent: a, cache: a }, t.memoizedState = n, t.lanes === 0 && (t.memoizedState = t.updateQueue.baseState = n), la(t, st, a)) : (a = i.cache, la(t, st, a), a !== n.cache && Sc(
          t,
          [st],
          l,
          !0
        ))), ft(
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
        }), a = t.pendingProps, a.name != null && a.name !== "auto" ? t.flags |= e === null ? 18882560 : 18874368 : Oe && Fr(t), e !== null && e.memoizedProps.name !== a.name ? t.flags |= 4194816 : An(e, t), ft(e, t, a.children, l), t.child;
      case 29:
        throw t.pendingProps;
    }
    throw Error(c(156, t.tag));
  }
  function Vl(e) {
    e.flags |= 4;
  }
  function cu(e, t, l, a, n) {
    var i;
    if ((i = (e.mode & 32) !== 0) && (i = l === null ? y0(t, a) : y0(t, a) && (a.src !== l.src || a.srcSet !== l.srcSet)), i) {
      if (e.flags |= 16777216, (n & 335544128) === n)
        if (e.stateNode.complete) e.flags |= 8192;
        else if (Mp()) e.flags |= 8192;
        else
          throw Xa = ao, Mc;
    } else e.flags &= -16777217;
  }
  function Qh(e, t) {
    if (t.type !== "stylesheet" || (t.state.loading & 4) !== 0)
      e.flags &= -16777217;
    else if (e.flags |= 16777216, !w0(t))
      if (Mp()) e.flags |= 8192;
      else
        throw Xa = ao, Mc;
  }
  function Eo(e, t) {
    t !== null && (e.flags |= 4), e.flags & 16384 && (t = e.tag !== 22 ? yf() : 536870912, e.lanes |= t, Un |= t);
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
  function Xb(e, t, l) {
    var a = t.pendingProps;
    switch (bc(t), t.tag) {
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
        return l = t.stateNode, a = null, e !== null && (a = e.memoizedState.cache), t.memoizedState.cache !== a && (t.flags |= 2048), Gl(st), ot(), l.pendingContext && (l.context = l.pendingContext, l.pendingContext = null), (e === null || e.child === null) && (En(t) ? Vl(t) : e === null || e.memoizedState.isDehydrated && (t.flags & 256) === 0 || (t.flags |= 1024, yc())), We(t), null;
      case 26:
        var n = t.type, i = t.memoizedState;
        return e === null ? (Vl(t), i !== null ? (We(t), Qh(t, i)) : (We(t), cu(
          t,
          n,
          null,
          a,
          l
        ))) : i ? i !== e.memoizedState ? (Vl(t), We(t), Qh(t, i)) : (We(t), t.flags &= -16777217) : (e = e.memoizedProps, e !== a && Vl(t), We(t), cu(
          t,
          n,
          e,
          a,
          l
        )), null;
      case 27:
        if (Cl(t), l = ze.current, n = t.type, e !== null && t.stateNode != null)
          e.memoizedProps !== a && Vl(t);
        else {
          if (!a) {
            if (t.stateNode === null)
              throw Error(c(166));
            return We(t), t.subtreeFlags &= -33554433, null;
          }
          e = at.current, En(t) ? Tg(t) : (e = f0(n, a, l), t.stateNode = e, Vl(t));
        }
        return We(t), t.subtreeFlags &= -33554433, null;
      case 5:
        if (Cl(t), n = t.type, e !== null && t.stateNode != null)
          e.memoizedProps !== a && Vl(t);
        else {
          if (!a) {
            if (t.stateNode === null)
              throw Error(c(166));
            return We(t), t.subtreeFlags &= -33554433, null;
          }
          if (i = at.current, En(t))
            Tg(t);
          else {
            var f = Fi(
              ze.current
            );
            switch (i) {
              case 1:
                i = f.createElementNS(
                  "http://www.w3.org/2000/svg",
                  n
                );
                break;
              case 2:
                i = f.createElementNS(
                  "http://www.w3.org/1998/Math/MathML",
                  n
                );
                break;
              default:
                switch (n) {
                  case "svg":
                    i = f.createElementNS(
                      "http://www.w3.org/2000/svg",
                      n
                    );
                    break;
                  case "math":
                    i = f.createElementNS(
                      "http://www.w3.org/1998/Math/MathML",
                      n
                    );
                    break;
                  case "script":
                    i = f.createElement("div"), i.innerHTML = "<script><\/script>", i = i.removeChild(
                      i.firstChild
                    );
                    break;
                  case "select":
                    i = typeof a.is == "string" ? f.createElement("select", {
                      is: a.is
                    }) : f.createElement("select"), a.multiple ? i.multiple = !0 : a.size && (i.size = a.size);
                    break;
                  default:
                    i = typeof a.is == "string" ? f.createElement(n, { is: a.is }) : f.createElement(n);
                }
            }
            i[bt] = t, i[At] = a;
            e: for (f = t.child; f !== null; ) {
              if (f.tag === 5 || f.tag === 6)
                i.appendChild(f.stateNode);
              else if (f.tag !== 4 && f.tag !== 27 && f.child !== null) {
                f.child.return = f, f = f.child;
                continue;
              }
              if (f === t) break e;
              for (; f.sibling === null; ) {
                if (f.return === null || f.return === t)
                  break e;
                f = f.return;
              }
              f.sibling.return = f.return, f = f.sibling;
            }
            t.stateNode = i;
            e: switch (Et(i, n, a), n) {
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
        return We(t), t.subtreeFlags &= -33554433, cu(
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
          if (e = ze.current, En(t)) {
            if (e = t.stateNode, l = t.memoizedProps, a = null, n = ht, n !== null)
              switch (n.tag) {
                case 27:
                case 5:
                  a = n.memoizedProps;
              }
            e[bt] = t, e = !!(e.nodeValue === l || a !== null && a.suppressHydrationWarning === !0 || Vp(e.nodeValue, l)), e || ta(t, !0);
          } else
            e = Fi(e).createTextNode(
              a
            ), e[bt] = t, t.stateNode = e;
        }
        return We(t), null;
      case 31:
        if (l = t.memoizedState, e === null || e.memoizedState !== null) {
          if (a = En(t), l !== null) {
            if (e === null) {
              if (!a) throw Error(c(318));
              if (e = t.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(c(557));
              e[bt] = t;
            } else
              Ha(), (t.flags & 128) === 0 && (t.memoizedState = null), t.flags |= 4;
            We(t), e = !1;
          } else
            l = yc(), e !== null && e.memoizedState !== null && (e.memoizedState.hydrationErrors = l), e = !0;
          if (!e)
            return t.flags & 256 ? ($t(t), t) : ($t(t), null);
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
              n[bt] = t;
            } else
              Ha(), (t.flags & 128) === 0 && (t.memoizedState = null), t.flags |= 4;
            We(t), n = !1;
          } else
            n = yc(), e !== null && e.memoizedState !== null && (e.memoizedState.hydrationErrors = n), n = !0;
          if (!n)
            return t.flags & 256 ? ($t(t), t) : ($t(t), null);
        }
        return $t(t), (t.flags & 128) !== 0 ? (t.lanes = l, t) : (l = a !== null, e = e !== null && e.memoizedState !== null, l && (a = t.child, n = null, a.alternate !== null && a.alternate.memoizedState !== null && a.alternate.memoizedState.cachePool !== null && (n = a.alternate.memoizedState.cachePool.pool), i = null, a.memoizedState !== null && a.memoizedState.cachePool !== null && (i = a.memoizedState.cachePool.pool), i !== n && (a.flags |= 2048)), l !== e && l && (t.child.flags |= 8192), Eo(t, t.updateQueue), We(t), null);
      case 4:
        return ot(), e === null && $u(t.stateNode.containerInfo), t.flags |= 67108864, We(t), null;
      case 10:
        return Gl(t.type), We(t), null;
      case 19:
        if (Dc(t), a = t.memoizedState, a === null) return We(t), null;
        if (n = (t.flags & 128) !== 0, i = a.rendering, i === null)
          if (n) Bi(a, !1);
          else {
            if (tt !== 0 || e !== null && (e.flags & 128) !== 0)
              for (e = t.child; e !== null; ) {
                if (i = oo(e), i !== null) {
                  for (t.flags |= 128, Bi(a, !1), e = i.updateQueue, t.updateQueue = e, Eo(t, e), t.subtreeFlags = 0, e = l, l = t.child; l !== null; )
                    xg(l, e), l = l.sibling;
                  return Di(
                    t,
                    wt.current & 1 | 2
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
          return a.rendering = e, a.tail = e.sibling, a.renderingStartTime = Bt(), e.sibling = null, i = wt.current, i = n ? i & 1 | 2 : i & 1, a.tailMode === "visible" || a.tailMode === "collapsed" || !l || Oe ? Di(t, i) : (l = i, Me(yt, t), Me(wt, l), _t === null && (_t = t)), Oe && Bl(t, a.treeForkCount), e;
        }
        return We(t), null;
      case 22:
      case 23:
        return $t(t), Rc(), a = t.memoizedState !== null, e !== null ? e.memoizedState !== null !== a && (t.flags |= 8192) : a && (t.flags |= 8192), a ? (l & 536870912) !== 0 && (t.flags & 128) === 0 && (We(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : We(t), l = t.updateQueue, l !== null && Eo(t, l.retryQueue), l = null, e !== null && e.memoizedState !== null && e.memoizedState.cachePool !== null && (l = e.memoizedState.cachePool.pool), a = null, t.memoizedState !== null && t.memoizedState.cachePool !== null && (a = t.memoizedState.cachePool.pool), a !== l && (t.flags |= 2048), e !== null && Ne(Ga), null;
      case 24:
        return l = null, e !== null && (l = e.memoizedState.cache), t.memoizedState.cache !== l && (t.flags |= 2048), Gl(st), We(t), null;
      case 25:
        return null;
      case 30:
        return t.flags |= 33554432, We(t), null;
    }
    throw Error(c(156, t.tag));
  }
  function $b(e, t) {
    switch (bc(t), t.tag) {
      case 1:
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 3:
        return Gl(st), ot(), e = t.flags, (e & 65536) !== 0 && (e & 128) === 0 ? (t.flags = e & -65537 | 128, t) : null;
      case 26:
      case 27:
      case 5:
        return Cl(t), null;
      case 31:
        if (t.memoizedState !== null) {
          if ($t(t), t.alternate === null)
            throw Error(c(340));
          Ha();
        }
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 13:
        if ($t(t), e = t.memoizedState, e !== null && e.dehydrated !== null) {
          if (t.alternate === null)
            throw Error(c(340));
          Ha();
        }
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 19:
        return Dc(t), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, e = t.memoizedState, e !== null && (e.rendering = null, e.tail = null), t.flags |= 4, t) : null;
      case 4:
        return ot(), null;
      case 10:
        return Gl(t.type), null;
      case 22:
      case 23:
        return $t(t), Rc(), e !== null && Ne(Ga), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 24:
        return Gl(st), null;
      case 25:
        return null;
      default:
        return null;
    }
  }
  function Zh(e, t) {
    switch (bc(t), t.tag) {
      case 3:
        Gl(st), ot();
        break;
      case 26:
      case 27:
      case 5:
        Cl(t);
        break;
      case 4:
        ot();
        break;
      case 31:
        t.memoizedState !== null && $t(t);
        break;
      case 13:
        $t(t);
        break;
      case 19:
        Dc(t);
        break;
      case 10:
        Gl(t.type);
        break;
      case 22:
      case 23:
        $t(t), Rc(), e !== null && Ne(Ga);
        break;
      case 24:
        Gl(st);
    }
  }
  function qi(e, t) {
    try {
      var l = t.updateQueue, a = l !== null ? l.lastEffect : null;
      if (a !== null) {
        var n = a.next;
        l = n;
        do {
          if ((l.tag & e) === e) {
            a = void 0;
            var i = l.create, f = l.inst;
            a = i(), f.destroy = a;
          }
          l = l.next;
        } while (l !== n);
      }
    } catch (x) {
      Qe(t, t.return, x);
    }
  }
  function ua(e, t, l) {
    try {
      var a = t.updateQueue, n = a !== null ? a.lastEffect : null;
      if (n !== null) {
        var i = n.next;
        a = i;
        do {
          if ((a.tag & e) === e) {
            var f = a.inst, x = f.destroy;
            if (x !== void 0) {
              f.destroy = void 0, n = t;
              var z = l, q = x;
              try {
                q();
              } catch (Q) {
                Qe(
                  n,
                  z,
                  Q
                );
              }
            }
          }
          a = a.next;
        } while (a !== i);
      }
    } catch (Q) {
      Qe(t, t.return, Q);
    }
  }
  function Kh(e) {
    var t = e.updateQueue;
    if (t !== null) {
      var l = e.stateNode;
      try {
        Lg(t, l);
      } catch (a) {
        Qe(e, e.return, a);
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
      Qe(e, t, a);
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
            var n = e.stateNode, i = Hl(e.memoizedProps, n);
            (n.ref === null || n.ref.name !== i) && (n.ref = l0(i)), a = n.ref;
            break;
          case 7:
            if (e.stateNode === null) {
              var f = new Jt(e);
              p(
                e.child,
                !1,
                Dx,
                f,
                void 0,
                void 0
              ), e.stateNode = f;
            }
            a = e.stateNode;
            break;
          default:
            a = e.stateNode;
        }
        typeof l == "function" ? e.refCleanup = l(a) : l.current = a;
      }
    } catch (x) {
      Qe(e, t, x);
    }
  }
  function St(e, t) {
    var l = e.ref, a = e.refCleanup;
    if (l !== null)
      if (typeof a == "function")
        try {
          a();
        } catch (n) {
          Qe(e, t, n);
        } finally {
          e.refCleanup = null, e = e.alternate, e != null && (e.refCleanup = null);
        }
      else if (typeof l == "function")
        try {
          l(null);
        } catch (n) {
          Qe(e, t, n);
        }
      else l.current = null;
  }
  function To(e, t) {
    if ((e.tag === 5 || e.tag === 27 || e.tag === 6) && e.alternate === null && t !== null)
      for (var l = 0; l < t.length; l++)
        s0(
          e.stateNode,
          t[l]
        );
  }
  function Fh(e) {
    for (var t = e.return; t !== null && (du(t) && s0(e.stateNode, t.stateNode), !uu(t)); )
      t = t.return;
  }
  function Gi(e) {
    for (var t = e.return; t !== null && (du(t) && Ux(e.stateNode, t.stateNode), !uu(t)); )
      t = t.return;
  }
  function uu(e) {
    return e.tag === 5 || e.tag === 3 || e.tag === 27;
  }
  function du(e) {
    return e && e.tag === 7 && e.stateNode !== null;
  }
  function fu(e) {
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
      Qe(e, e.return, n);
    }
  }
  function gu(e, t, l) {
    try {
      var a = e.stateNode;
      mx(a, e.type, l, t), a[At] = t;
    } catch (n) {
      Qe(e, e.return, n);
    }
  }
  function Wh(e) {
    return e.tag === 5 || e.tag === 3 || e.tag === 26 || e.tag === 27 && va(e.type) || e.tag === 4;
  }
  function hu(e) {
    e: for (; ; ) {
      for (; e.sibling === null; ) {
        if (e.return === null || Wh(e.return)) return null;
        e = e.return;
      }
      for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
        if (e.tag === 27 && va(e.type) || e.flags & 2 || e.child === null || e.tag === 4) continue e;
        e.child.return = e, e = e.child;
      }
      if (!(e.flags & 2)) return e.stateNode;
    }
  }
  function pu(e, t, l, a) {
    var n = e.tag;
    if (n === 5 || n === 6)
      n = e.stateNode, t ? (l.nodeType === 9 ? l.body : l.nodeName === "HTML" ? l.ownerDocument.body : l).insertBefore(n, t) : (t = l.nodeType === 9 ? l.body : l.nodeName === "HTML" ? l.ownerDocument.body : l, t.appendChild(n), l = l._reactRootContainer, l != null || t.onclick !== null || (t.onclick = vl)), To(e, a), Ye = !0;
    else if (n !== 4 && (n === 27 && (To(e, a), a = null, va(e.type) && (l = e.stateNode, t = null)), e = e.child, e !== null))
      for (pu(
        e,
        t,
        l,
        a
      ), e = e.sibling; e !== null; )
        pu(
          e,
          t,
          l,
          a
        ), e = e.sibling;
  }
  function _o(e, t, l, a) {
    var n = e.tag;
    if (n === 5 || n === 6)
      n = e.stateNode, t ? l.insertBefore(n, t) : l.appendChild(n), To(e, a), Ye = !0;
    else if (n !== 4 && (n === 27 && (To(e, a), a = null, va(e.type) && (l = e.stateNode)), e = e.child, e !== null))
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
      Et(t, a, l), t[bt] = e, t[At] = l;
    } catch (i) {
      Qe(e, e.return, i);
    }
  }
  var Mo = !1, Vt = null;
  function Ph(e) {
    (e.tag === 30 || (e.subtreeFlags & 33554432) !== 0) && (Mo = !0);
  }
  var wl = null;
  function ep() {
    var e = wl;
    return wl = null, e;
  }
  var Rt = 0;
  function Cn(e, t, l, a, n) {
    return Rt = 0, tp(
      e.child,
      t,
      l,
      a,
      n
    );
  }
  function tp(e, t, l, a, n) {
    for (var i = !1; e !== null; ) {
      if (e.tag === 5) {
        var f = e.stateNode;
        if (a !== null) {
          var x = Iu(f);
          a.push(x), x.view && (i = !0);
        } else
          i || Iu(f).view && (i = !0);
        Mo = !0, e0(
          f,
          Rt === 0 ? t : t + "_" + Rt,
          l
        ), Rt++;
      } else (e.tag !== 22 || e.memoizedState === null) && (e.tag === 30 && n || tp(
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
  function Sl(e, t) {
    for (; e !== null; )
      e.tag === 5 ? t0(e.stateNode, e.memoizedProps) : (e.tag !== 22 || e.memoizedState === null) && (e.tag === 30 && t || Sl(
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
          t = Ll(t.default, t.share), t !== "none" && (Cn(
            e,
            l,
            t,
            null,
            !1
          ) || Sl(e.child, !1));
        }
        e = e.sibling;
      }
  }
  function mu(e, t) {
    if (e.tag === 30) {
      var l = e.stateNode, a = e.memoizedProps, n = Hl(a, l), i = Ll(
        a.default,
        l.paired ? a.share : a.enter
      );
      i !== "none" ? Cn(e, n, i, null, !1) ? (zo(e), l.paired || t || Bn(e, a.onEnter)) : Sl(e.child, !1) : zo(e);
    } else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        mu(e, t), e = e.sibling;
    else zo(e);
  }
  function vu(e) {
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
                  var i = Ll(
                    l.default,
                    l.share
                  );
                  if (i !== "none" && (Cn(
                    e,
                    a,
                    i,
                    null,
                    !1
                  ) ? (i = e.stateNode, n.paired = i, i.paired = n, Bn(e, l.onShare)) : Sl(e.child, !1)), t.delete(a), t.size === 0) break;
                }
              }
            }
            vu(e);
          }
          e = e.sibling;
        }
    }
  }
  function bu(e) {
    if (e.tag === 30) {
      var t = e.memoizedProps, l = Hl(t, e.stateNode), a = Vt !== null ? Vt.get(l) : void 0, n = Ll(
        t.default,
        a !== void 0 ? t.share : t.exit
      );
      n !== "none" && (Cn(e, l, n, null, !1) ? a !== void 0 ? (n = e.stateNode, a.paired = n, n.paired = a, Vt.delete(l), Bn(e, t.onShare)) : Bn(e, t.onExit) : Sl(e.child, !1)), Vt !== null && vu(e);
    } else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        bu(e), e = e.sibling;
    else
      Vt !== null && vu(e);
  }
  function lp(e) {
    for (e = e.child; e !== null; ) {
      if (e.tag === 30) {
        var t = e.memoizedProps, l = Hl(t, e.stateNode);
        t = Ll(t.default, t.update), e.flags &= -5, t !== "none" && Cn(
          e,
          l,
          t,
          e.memoizedState = [],
          !1
        );
      } else
        (e.subtreeFlags & 33554432) !== 0 && lp(e);
      e = e.sibling;
    }
  }
  function xu(e) {
    if ((e.subtreeFlags & 18874368) !== 0)
      for (e = e.child; e !== null; ) {
        if (e.tag !== 22 || e.memoizedState === null) {
          if (e.tag === 30 && (e.flags & 18874368) !== 0) {
            var t = e.stateNode;
            t.paired !== null && (t.paired = null, Sl(e.child, !1));
          }
          xu(e);
        }
        e = e.sibling;
      }
  }
  function No(e) {
    if (e.tag === 30)
      e.stateNode.paired = null, Sl(e.child, !1), xu(e);
    else if ((e.subtreeFlags & 33554432) !== 0)
      for (e = e.child; e !== null; )
        No(e), e = e.sibling;
    else xu(e);
  }
  function ap(e) {
    for (e = e.child; e !== null; )
      e.tag === 30 ? Sl(e.child, !1) : (e.subtreeFlags & 33554432) !== 0 && ap(e), e = e.sibling;
  }
  function yu(e, t, l, a, n, i, f) {
    for (var x = !1; t !== null; ) {
      if (t.tag === 5) {
        var z = t.stateNode;
        if (i !== null && Rt < i.length) {
          var q = i[Rt], Q = Iu(z);
          (q.view || Q.view) && (x = !0);
          var ae;
          if (ae = (e.flags & 4) === 0)
            if (Q.clip) ae = !0;
            else {
              ae = q.rect;
              var L = Q.rect;
              ae = ae.y !== L.y || ae.x !== L.x || ae.height !== L.height || ae.width !== L.width;
            }
          ae && (e.flags |= 4), Q.abs ? Q = !q.abs : (q = q.rect, Q = Q.rect, Q = q.height !== Q.height || q.width !== Q.width), Q && (e.flags |= 32);
        } else e.flags |= 32;
        (e.flags & 4) !== 0 && e0(
          z,
          Rt === 0 ? l : l + "_" + Rt,
          n
        ), x && (e.flags & 4) !== 0 || (wl === null && (wl = []), wl.push(
          z,
          Rt === 0 ? a : a + "_" + Rt,
          t.memoizedProps
        )), Rt++;
      } else (t.tag !== 22 || t.memoizedState === null) && (t.tag === 30 && f ? e.flags |= t.flags & 32 : yu(
        e,
        t.child,
        l,
        a,
        n,
        i,
        f
      ) && (x = !0));
      t = t.sibling;
    }
    return x;
  }
  function np(e, t) {
    for (e = e.child; e !== null; ) {
      if (e.tag === 30) {
        var l = e.memoizedProps, a = e.stateNode, n = Hl(l, a), i = Ll(l.default, l.update), f;
        f = e.memoizedState, e.memoizedState = null, a = e;
        var x = e.child;
        Rt = 0, n = yu(
          a,
          x,
          n,
          n,
          i,
          f,
          !1
        ), (e.flags & 4) !== 0 && n && Bn(e, l.onUpdate);
      } else
        (e.subtreeFlags & 33554432) !== 0 && np(e);
      e = e.sibling;
    }
  }
  var pt = !1, $e = !1, El = !1, wu = !1, ip = typeof WeakSet == "function" ? WeakSet : Set, mt = null, Tl = !1, Yi = !1, jo = !1, Su = !1;
  function Vb(e, t, l) {
    if (e = e.containerInfo, Zu = Jn, e = cg(e), sc(e)) {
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
            var i = n.anchorOffset, f = n.focusNode;
            n = n.focusOffset;
            try {
              a.nodeType, f.nodeType;
            } catch {
              a = null;
              break e;
            }
            var x = 0, z = -1, q = -1, Q = 0, ae = 0, L = e, $ = null;
            t: for (; ; ) {
              for (var fe; L !== a || i !== 0 && L.nodeType !== 3 || (z = x + i), L !== f || n !== 0 && L.nodeType !== 3 || (q = x + n), L.nodeType === 3 && (x += L.nodeValue.length), (fe = L.firstChild) !== null; )
                $ = L, L = fe;
              for (; ; ) {
                if (L === e) break t;
                if ($ === a && ++Q === i && (z = x), $ === f && ++ae === n && (q = x), (fe = L.nextSibling) !== null) break;
                L = $, $ = L.parentNode;
              }
              L = fe;
            }
            a = z === -1 || q === -1 ? null : { start: z, end: q };
          } else a = null;
        }
      a = a || { start: 0, end: 0 };
    } else a = null;
    for (Ku = { focusedElem: e, selectionRange: a }, Jn = !1, l = (l & 335544064) === l, mt = t, t = l ? 9270 : 1024; mt !== null; ) {
      if (e = mt, l && (a = e.deletions, a !== null))
        for (i = 0; i < a.length; i++)
          l && bu(a[i]);
      if (e.alternate === null && (e.flags & 2) !== 0)
        l && Ph(e), Ao(l);
      else {
        if (e.tag === 22) {
          if (a = e.alternate, e.memoizedState !== null) {
            a !== null && a.memoizedState === null && l && bu(a), Ao(l);
            continue;
          } else if (a !== null && a.memoizedState !== null) {
            l && Ph(e), Ao(l);
            continue;
          }
        }
        a = e.child, (e.subtreeFlags & t) !== 0 && a !== null ? (a.return = e, mt = a) : (l && lp(e), Ao(l));
      }
    }
    Vt = null;
  }
  function Ao(e) {
    for (; mt !== null; ) {
      var t = mt, l = e, a = t.alternate, n = t.flags;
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
              var f = Qa(
                t.type,
                n
              );
              l = i.getSnapshotBeforeUpdate(
                f,
                a
              ), i.__reactInternalSnapshotBeforeUpdate = l;
            } catch (x) {
              Qe(t, t.return, x);
            }
          }
          break;
        case 3:
          if ((n & 1024) !== 0) {
            if (a = t.stateNode.containerInfo, l = a.nodeType, l === 9)
              td(a);
            else if (l === 1)
              switch (a.nodeName) {
                case "HEAD":
                case "HTML":
                case "BODY":
                  td(a);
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
          l && a !== null && (l = Hl(
            a.memoizedProps,
            a.stateNode
          ), n = t.memoizedProps, n = Ll(n.default, n.update), n !== "none" && Cn(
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
        a.return = t.return, mt = a;
        break;
      }
      mt = t.return;
    }
  }
  function rp(e, t, l) {
    var a = l.flags;
    switch (l.tag) {
      case 0:
      case 11:
      case 15:
        _l(e, l), a & 4 && qi(5, l);
        break;
      case 1:
        if (_l(e, l), a & 4)
          if (e = l.stateNode, t === null)
            try {
              e.componentDidMount();
            } catch (f) {
              Qe(l, l.return, f);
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
            } catch (f) {
              Qe(
                l,
                l.return,
                f
              );
            }
          }
        a & 64 && Kh(l), a & 512 && yl(l, l.return);
        break;
      case 3:
        if (_l(e, l), a & 64 && (e = l.updateQueue, e !== null)) {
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
          } catch (f) {
            Qe(l, l.return, f);
          }
        }
        break;
      case 27:
        t === null && a & 4 && Ih(l);
      case 26:
      case 5:
        _l(e, l), t === null && a & 4 && fu(l), a & 512 && yl(l, l.return);
        break;
      case 12:
        _l(e, l);
        break;
      case 31:
        _l(e, l), a & 4 && up(e, l);
        break;
      case 13:
        _l(e, l), a & 4 && dp(e, l), a & 64 && (e = l.memoizedState, e !== null && (e = e.dehydrated, e !== null && (l = ax.bind(
          null,
          l
        ), kx(e, l))));
        break;
      case 22:
        if (a = l.memoizedState !== null || pt, !a) {
          var i = t !== null && t.memoizedState !== null || $e;
          t = pt, n = $e, pt = a, ($e = i) && !n ? (a = 2, (l.subtreeFlags & 8772) !== 0 && (a |= 1), fl(
            e,
            l,
            a
          )) : _l(e, l), pt = t, $e = n;
        }
        break;
      case 30:
        _l(e, l), a & 512 && yl(l, l.return);
        break;
      case 7:
        a & 512 && yl(l, l.return);
      default:
        _l(e, l);
    }
  }
  function Eu(e, t) {
    for (e = e.child; e !== null; )
      op(e, t), e = e.sibling;
  }
  function op(e, t) {
    switch (e.tag) {
      case 5:
      case 26:
        try {
          var l = e.stateNode;
          if (t) {
            var a = l.style;
            typeof a.setProperty == "function" ? a.setProperty("display", "none", "important") : a.display = "none";
          } else {
            var n = e.stateNode, i = e.memoizedProps.style, f = i != null && i.hasOwnProperty("display") ? i.display : null;
            n.style.display = f == null || typeof f == "boolean" ? "" : ("" + f).trim();
          }
        } catch (z) {
          Qe(e, e.return, z);
        }
        Tu(e, t);
        break;
      case 6:
        try {
          e.stateNode.nodeValue = t ? "" : e.memoizedProps, Ye = !0;
        } catch (z) {
          Qe(e, e.return, z);
        }
        break;
      case 18:
        try {
          var x = e.stateNode;
          t ? Pp(x, !0) : Pp(e.stateNode, !1);
        } catch (z) {
          Qe(e, e.return, z);
        }
        break;
      case 22:
      case 23:
        e.memoizedState === null && Eu(e, t);
        break;
      default:
        Eu(e, t);
    }
  }
  function Tu(e, t) {
    if (e.subtreeFlags & 67108864)
      for (e = e.child; e !== null; ) {
        e: {
          var l = e, a = t;
          switch (l.tag) {
            case 4:
              op(l, a);
              break e;
            case 22:
              l.memoizedState === null && Tu(l, a);
              break e;
            default:
              Tu(l, a);
          }
        }
        e = e.sibling;
      }
  }
  function sp(e) {
    var t = e.alternate;
    t !== null && (e.alternate = null, sp(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && Dr(t)), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
  }
  var Ie = null, Ot = !1;
  function ul(e, t, l) {
    for (l = l.child; l !== null; )
      cp(e, t, l), l = l.sibling;
  }
  function cp(e, t, l) {
    if (qt && typeof qt.onCommitFiberUnmount == "function")
      try {
        qt.onCommitFiberUnmount(di, l);
      } catch {
      }
    switch (l.tag) {
      case 26:
        $e || St(l, t), ul(
          e,
          t,
          l
        ), l.memoizedState ? l.memoizedState.count-- : l.stateNode && !$e && (l = l.stateNode, l.parentNode.removeChild(l));
        break;
      case 27:
        $e || St(l, t), Gi(l);
        var a = Ie, n = Ot;
        va(l.type) && (Ie = l.stateNode, Ot = !1), ul(
          e,
          t,
          l
        ), g0(
          l.stateNode,
          l.type,
          l.memoizedProps
        ), Ie = a, Ot = n;
        break;
      case 5:
        $e || St(l, t), Gi(l);
      case 6:
        if (l.tag === 6 && Gi(l), a = Ie, n = Ot, Ie = null, ul(
          e,
          t,
          l
        ), Ie = a, Ot = n, Ie !== null)
          if (Ot)
            try {
              (Ie.nodeType === 9 ? Ie.body : Ie.nodeName === "HTML" ? Ie.ownerDocument.body : Ie).removeChild(l.stateNode), Ye = !0;
            } catch (i) {
              Qe(
                l,
                t,
                i
              );
            }
          else
            try {
              Ie.removeChild(l.stateNode), Ye = !0;
            } catch (i) {
              Qe(
                l,
                t,
                i
              );
            }
        break;
      case 18:
        Ie !== null && (Ot ? (e = Ie, Ip(
          e.nodeType === 9 ? e.body : e.nodeName === "HTML" ? e.ownerDocument.body : e,
          l.stateNode
        ), Fn(e)) : Ip(Ie, l.stateNode));
        break;
      case 4:
        a = Ie, n = Ot, Ie = l.stateNode.containerInfo, Ot = !0, ul(
          e,
          t,
          l
        ), Ie = a, Ot = n;
        break;
      case 0:
      case 11:
      case 14:
      case 15:
        ua(2, l, t), $e || ua(4, l, t), ul(
          e,
          t,
          l
        );
        break;
      case 1:
        $e || (St(l, t), a = l.stateNode, typeof a.componentWillUnmount == "function" && Jh(
          l,
          t,
          a
        )), ul(
          e,
          t,
          l
        );
        break;
      case 21:
        ul(
          e,
          t,
          l
        );
        break;
      case 22:
        $e = (a = $e) || l.memoizedState !== null, ul(
          e,
          t,
          l
        ), $e = a;
        break;
      case 30:
        St(l, t), ul(
          e,
          t,
          l
        );
        break;
      case 7:
        $e || St(l, t), ul(
          e,
          t,
          l
        );
        break;
      default:
        ul(
          e,
          t,
          l
        );
    }
  }
  function up(e, t) {
    if (t.memoizedState === null && (e = t.alternate, e !== null && (e = e.memoizedState, e !== null))) {
      e = e.dehydrated;
      try {
        Fn(e);
      } catch (l) {
        Qe(t, t.return, l);
      }
    }
  }
  function dp(e, t) {
    if (t.memoizedState === null && (e = t.alternate, e !== null && (e = e.memoizedState, e !== null && (e = e.dehydrated, e !== null))))
      try {
        Fn(e);
      } catch (l) {
        Qe(t, t.return, l);
      }
  }
  function Qb(e) {
    switch (e.tag) {
      case 31:
      case 13:
      case 19:
        var t = e.stateNode;
        return t === null && (t = e.stateNode = new ip()), t;
      case 22:
        return e = e.stateNode, t = e._retryCache, t === null && (t = e._retryCache = new ip()), t;
      default:
        throw Error(c(435, e.tag));
    }
  }
  function Co(e, t) {
    var l = Qb(e);
    t.forEach(function(a) {
      if (!l.has(a)) {
        l.add(a);
        var n = nx.bind(null, e, a);
        a.then(n, n);
      }
    });
  }
  function Nt(e, t, l) {
    var a = t.deletions;
    if (a !== null)
      for (var n = 0; n < a.length; n++) {
        var i = a[n], f = e, x = t, z = x;
        e: for (; z !== null; ) {
          switch (z.tag) {
            case 27:
              if (va(z.type)) {
                Ie = z.stateNode, Ot = !1;
                break e;
              }
              break;
            case 5:
              Ie = z.stateNode, Ot = !1;
              break e;
            case 3:
            case 4:
              Ie = z.stateNode.containerInfo, Ot = !0;
              break e;
          }
          z = z.return;
        }
        if (Ie === null) throw Error(c(160));
        cp(f, x, i), Ie = null, Ot = !1, f = i.alternate, f !== null && (f.return = null), i.return = null;
      }
    if (t.subtreeFlags & 13886)
      for (t = t.child; t !== null; )
        fp(t, e, l), t = t.sibling;
  }
  var dl = null;
  function fp(e, t, l) {
    var a = e.alternate, n = e.flags;
    switch (e.tag) {
      case 0:
      case 11:
      case 14:
      case 15:
        if (n & 4 && (a = e.updateQueue, a = a !== null ? a.events : null, a !== null))
          for (var i = 0; i < a.length; i++) {
            var f = a[i];
            f.ref.impl = f.nextImpl;
          }
        Nt(t, e, l), jt(e), n & 4 && (ua(3, e, e.return), qi(3, e), ua(5, e, e.return));
        break;
      case 1:
        Nt(t, e, l), jt(e), n & 512 && ($e || a === null || St(a, a.return)), n & 64 && pt && (e = e.updateQueue, e !== null && (t = e.callbacks, t !== null && (l = e.shared.hiddenCallbacks, e.shared.hiddenCallbacks = l === null ? t : l.concat(t))));
        break;
      case 26:
        if (i = dl, Nt(t, e, l), jt(e), n & 512 && ($e || a === null || St(a, a.return)), n & 4)
          if (n = a !== null ? a.memoizedState : null, l = e.memoizedState, a === null)
            if (l === null)
              if (e.stateNode === null)
                if (pt)
                  e.stateNode = Jp(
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
                        a = n.getElementsByTagName("title")[0], (!a || a[hi] || a[bt] || a.namespaceURI === "http://www.w3.org/2000/svg" || a.hasAttribute("itemprop")) && (a = n.createElement(t), n.head.insertBefore(
                          a,
                          n.querySelector("head > title")
                        )), Et(a, t, l), a[bt] = e, gt(a), t = a;
                        break e;
                      case "link":
                        if (i = x0(
                          "link",
                          "href",
                          n
                        ).get(t + (l.href || ""))) {
                          for (f = 0; f < i.length; f++)
                            if (a = i[f], a.getAttribute("href") === (l.href == null || l.href === "" ? null : l.href) && a.getAttribute("rel") === (l.rel == null ? null : l.rel) && a.getAttribute("title") === (l.title == null ? null : l.title) && a.getAttribute("crossorigin") === (l.crossOrigin == null ? null : l.crossOrigin)) {
                              i.splice(f, 1);
                              break t;
                            }
                        }
                        a = n.createElement(t), Et(a, t, l), n.head.appendChild(a);
                        break;
                      case "meta":
                        if (i = x0(
                          "meta",
                          "content",
                          n
                        ).get(t + (l.content || ""))) {
                          for (f = 0; f < i.length; f++)
                            if (a = i[f], a.getAttribute("content") === (l.content == null ? null : "" + l.content) && a.getAttribute("name") === (l.name == null ? null : l.name) && a.getAttribute("property") === (l.property == null ? null : l.property) && a.getAttribute("http-equiv") === (l.httpEquiv == null ? null : l.httpEquiv) && a.getAttribute("charset") === (l.charSet == null ? null : l.charSet)) {
                              i.splice(f, 1);
                              break t;
                            }
                        }
                        a = n.createElement(t), Et(a, t, l), n.head.appendChild(a);
                        break;
                      default:
                        throw Error(c(468, t));
                    }
                    a[bt] = e, gt(a), t = a;
                  }
                  e.stateNode = t;
                }
              else
                pt || sd(i, e.type, e.stateNode);
            else
              e.stateNode = b0(
                i,
                l,
                e.memoizedProps
              );
          else
            n !== l ? (n === null ? (t = a.stateNode, t === null || $e || t.parentNode.removeChild(t)) : n.count--, l === null ? pt || sd(i, e.type, e.stateNode) : b0(i, l, e.memoizedProps)) : l === null && e.stateNode !== null && gu(
              e,
              e.memoizedProps,
              a.memoizedProps
            );
        break;
      case 27:
        Nt(t, e, l), jt(e), n & 512 && ($e || a === null || St(a, a.return)), a !== null && n & 4 && gu(
          e,
          e.memoizedProps,
          a.memoizedProps
        );
        break;
      case 5:
        if (i = El, El = !1, Nt(t, e, l), El = i, jt(e), n & 512 && ($e || a === null || St(a, a.return)), e.flags & 32) {
          t = e.stateNode;
          try {
            gn(t, ""), Ye = !0;
          } catch (Q) {
            Qe(e, e.return, Q);
          }
        }
        n & 4 && e.stateNode != null && (t = e.memoizedProps, gu(
          e,
          t,
          a !== null ? a.memoizedProps : t
        )), n & 1024 && (wu = !0);
        break;
      case 6:
        if (Nt(t, e, l), jt(e), n & 4) {
          if (e.stateNode === null)
            throw Error(c(162));
          t = e.memoizedProps, l = e.stateNode;
          try {
            l.nodeValue = t, Ye = !0;
          } catch (Q) {
            Qe(e, e.return, Q);
          }
        }
        break;
      case 3:
        if (Ye = !1, Qo = null, i = dl, dl = Wi(t.containerInfo), Nt(t, e, l), dl = i, jt(e), n & 4 && a !== null && a.memoizedState.isDehydrated)
          try {
            Fn(t.containerInfo);
          } catch (Q) {
            Qe(e, e.return, Q);
          }
        wu && (wu = !1, gp(e)), Ye = !1;
        break;
      case 4:
        n = El, El = pt, a = Of(), i = dl, dl = Wi(
          e.stateNode.containerInfo
        ), Nt(t, e, l), jt(e), dl = i, Ye && Yi && (jo = !0), Ye = a, El = n;
        break;
      case 12:
        Nt(t, e, l), jt(e);
        break;
      case 31:
        Nt(t, e, l), jt(e), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 13:
        Nt(t, e, l), jt(e), e.child.flags & 8192 && e.memoizedState !== null != (a !== null && a.memoizedState !== null) && (Do = Bt()), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 22:
        i = e.memoizedState !== null, f = a !== null && a.memoizedState !== null;
        var x = pt, z = $e, q = El;
        pt = x || i, El = q || i, $e = z || f, Nt(t, e, l), $e = z, El = q, pt = x, jt(e), n & 8192 && (t = e.stateNode, t._visibility = i ? t._visibility & -2 : t._visibility | 1, !i || a === null || f || pt || $e || (t = f || $e, l = pt, a = $e, pt = i || pt, $e = t, da(e, 2), pt = l, $e = a), !i && El || Eu(e, i)), n & 4 && (t = e.updateQueue, t !== null && (l = t.retryQueue, l !== null && (t.retryQueue = null, Co(e, l))));
        break;
      case 19:
        Nt(t, e, l), jt(e), n & 4 && (t = e.updateQueue, t !== null && (e.updateQueue = null, Co(e, t)));
        break;
      case 30:
        n & 512 && ($e || a === null || St(a, a.return)), n = Of(), i = Yi, f = (l & 335544064) === l, x = e.memoizedProps, Yi = f && Ll(
          x.default,
          x.update
        ) !== "none", Nt(t, e, l), jt(e), f && a !== null && Ye && (e.flags |= 4), Yi = i, Ye = n;
        break;
      case 21:
        break;
      case 7:
        n & 512 && ($e || a === null || St(a, a.return)), a && a.stateNode !== null && (a.stateNode._fragmentFiber = e);
      default:
        Nt(t, e, l), jt(e);
    }
  }
  function jt(e) {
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
          if (du(n)) {
            var i = n.stateNode;
            a === null ? a = [i] : a.push(i);
          }
          if (uu(n)) break;
          n = n.return;
        }
        var f = a;
        if (l == null) throw Error(c(160));
        switch (l.tag) {
          case 27:
            var x = l.stateNode, z = hu(e);
            _o(
              e,
              z,
              x,
              f
            );
            break;
          case 5:
            var q = l.stateNode;
            l.flags & 32 && (gn(q, ""), l.flags &= -33);
            var Q = hu(e);
            _o(
              e,
              Q,
              q,
              f
            );
            break;
          case 3:
          case 4:
            var ae = l.stateNode.containerInfo, L = hu(e);
            pu(
              e,
              L,
              ae,
              f
            );
            break;
          default:
            throw Error(c(161));
        }
      } catch ($) {
        Qe(e, e.return, $);
      }
      e.flags &= -3;
    }
    t & 4096 && (e.flags &= -4097);
  }
  function gp(e) {
    if (e.subtreeFlags & 1024)
      for (e = e.child; e !== null; ) {
        var t = e;
        gp(t), t.tag === 5 && t.flags & 1024 && (t = t.stateNode, Jn = !0, t.reset(), Jn = !1), e = e.sibling;
      }
  }
  function Rn(e, t) {
    if (t.subtreeFlags & 9270)
      for (t = t.child; t !== null; )
        hp(t, e), t = t.sibling;
    else np(t);
  }
  function hp(e, t) {
    var l = e.alternate;
    if (l === null) mu(e, !1);
    else
      switch (e.tag) {
        case 3:
          if (Su = Tl = !1, ep(), Rn(t, e), !Tl && !jo) {
            if (e = wl, e !== null)
              for (var a = 0; a < e.length; a += 3) {
                l = e[a];
                var n = e[a + 1];
                t0(l, e[a + 2]), l = l.ownerDocument.documentElement, l !== null && l.animate(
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
            )), Su = !0;
          }
          wl = null;
          break;
        case 5:
          Rn(t, e);
          break;
        case 4:
          a = Tl, Tl = !1, Rn(t, e), Tl && (jo = !0), Tl = a;
          break;
        case 22:
          e.memoizedState === null && (l.memoizedState !== null ? mu(e, !1) : Rn(t, e));
          break;
        case 30:
          a = Tl, n = ep(), Tl = !1, Rn(t, e), Tl && (e.flags |= 4);
          var i = e.memoizedProps, f = e.stateNode;
          t = Hl(i, f), f = Hl(l.memoizedProps, f);
          var x = Ll(i.default, i.update);
          x === "none" ? t = !1 : (i = l.memoizedState, l.memoizedState = null, l = e.child, Rt = 0, t = yu(
            e,
            l,
            t,
            f,
            x,
            i,
            !0
          ), Rt !== (i === null ? 0 : i.length) && (e.flags |= 32)), (e.flags & 4) !== 0 && t ? (Bn(
            e,
            e.memoizedProps.onUpdate
          ), wl = n) : n !== null && (n.push.apply(n, wl), wl = n), Tl = (e.flags & 32) !== 0 ? !0 : a;
          break;
        default:
          Rn(t, e);
      }
  }
  function _l(e, t) {
    if (t.subtreeFlags & 8772)
      for (t = t.child; t !== null; )
        rp(e, t.alternate, t), t = t.sibling;
  }
  function da(e, t) {
    for (e = e.child; e !== null; ) {
      var l = e, a = t;
      switch (l.tag) {
        case 0:
        case 11:
        case 14:
        case 15:
          ua(4, l, l.return), da(
            l,
            a
          );
          break;
        case 1:
          St(l, l.return);
          var n = l.stateNode;
          typeof n.componentWillUnmount == "function" && Jh(
            l,
            l.return,
            n
          ), da(
            l,
            a
          );
          break;
        case 27:
          (a & 2) !== 0 && g0(
            l.stateNode,
            l.type,
            l.memoizedProps
          );
        case 5:
          St(l, l.return), l.tag !== 5 && l.tag !== 27 || Gi(l), da(
            l,
            a
          );
          break;
        case 6:
          Gi(l);
          break;
        case 26:
          St(l, l.return), n = l.stateNode, l.memoizedState !== null || n === null || $e || n.parentNode.removeChild(n), da(
            l,
            a
          );
          break;
        case 22:
          l.memoizedState === null && da(
            l,
            a
          );
          break;
        case 30:
          St(l, l.return), da(
            l,
            a
          );
          break;
        case 7:
          St(l, l.return);
        default:
          da(
            l,
            a
          );
      }
      e = e.sibling;
    }
  }
  function fl(e, t, l) {
    for (l = (t.subtreeFlags & 8772) !== 0 ? l : l & -2, t = t.child; t !== null; ) {
      var a = t.alternate, n = e, i = t, f = i.flags, x = (l & 1) !== 0;
      switch (i.tag) {
        case 0:
        case 11:
        case 15:
          fl(
            n,
            i,
            l
          ), qi(4, i);
          break;
        case 1:
          if (fl(
            n,
            i,
            l
          ), a = i, n = a.stateNode, typeof n.componentDidMount == "function")
            try {
              n.componentDidMount();
            } catch (Q) {
              Qe(a, a.return, Q);
            }
          if (a = i, n = a.updateQueue, n !== null) {
            var z = a.stateNode;
            try {
              var q = n.shared.hiddenCallbacks;
              if (q !== null)
                for (n.shared.hiddenCallbacks = null, n = 0; n < q.length; n++)
                  Hg(q[n], z);
            } catch (Q) {
              Qe(a, a.return, Q);
            }
          }
          x && f & 64 && Kh(i), yl(i, i.return);
          break;
        case 27:
          (l & 2) !== 0 && Ih(i);
        case 5:
          i.tag !== 5 && i.tag !== 27 || Fh(i), fl(
            n,
            i,
            l
          ), x && a === null && f & 4 && fu(i), yl(i, i.return);
          break;
        case 6:
          Fh(i);
          break;
        case 26:
          z = i.stateNode, i.memoizedState !== null || z === null || pt || sd(
            Wi(z.ownerDocument),
            i.type,
            z
          ), fl(
            n,
            i,
            l
          ), x && a === null && f & 4 && fu(i), yl(i, i.return);
          break;
        case 12:
          fl(
            n,
            i,
            l
          );
          break;
        case 31:
          fl(
            n,
            i,
            l
          ), x && f & 4 && up(n, i);
          break;
        case 13:
          fl(
            n,
            i,
            l
          ), x && f & 4 && dp(n, i);
          break;
        case 22:
          i.memoizedState === null && fl(
            n,
            i,
            l
          ), yl(i, i.return);
          break;
        case 30:
          fl(
            n,
            i,
            l
          ), yl(i, i.return);
          break;
        case 7:
          yl(i, i.return);
        default:
          fl(
            n,
            i,
            l
          );
      }
      t = t.sibling;
    }
  }
  function _u(e, t) {
    var l = null;
    e !== null && e.memoizedState !== null && e.memoizedState.cachePool !== null && (l = e.memoizedState.cachePool.pool), e = null, t.memoizedState !== null && t.memoizedState.cachePool !== null && (e = t.memoizedState.cachePool.pool), e !== l && (e != null && e.refCount++, l != null && zi(l));
  }
  function Mu(e, t) {
    e = null, t.alternate !== null && (e = t.alternate.memoizedState.cache), t = t.memoizedState.cache, t !== e && (t.refCount++, e != null && zi(e));
  }
  function il(e, t, l, a) {
    var n = (l & 335544064) === l;
    if (t.subtreeFlags & (n ? 10262 : 10256))
      for (t = t.child; t !== null; )
        pp(
          e,
          t,
          l,
          a
        ), t = t.sibling;
    else n && ap(t);
  }
  function pp(e, t, l, a) {
    var n = (l & 335544064) === l;
    n && t.alternate === null && t.return !== null && t.return.alternate !== null && No(t);
    var i = t.flags;
    switch (t.tag) {
      case 0:
      case 11:
      case 15:
        il(
          e,
          t,
          l,
          a
        ), i & 2048 && qi(9, t);
        break;
      case 1:
        il(
          e,
          t,
          l,
          a
        );
        break;
      case 3:
        il(
          e,
          t,
          l,
          a
        ), n && Su && (e = e.containerInfo, e = e.nodeType === 9 ? e.body : e.nodeName === "HTML" ? e.ownerDocument.body : e, e.style.viewTransitionName === "root" && (e.style.viewTransitionName = ""), e = e.ownerDocument.documentElement, e !== null && e.style.viewTransitionName === "none" && (e.style.viewTransitionName = "")), i & 2048 && (i = null, t.alternate !== null && (i = t.alternate.memoizedState.cache), t = t.memoizedState.cache, t !== i && (t.refCount++, i != null && zi(i)));
        break;
      case 12:
        if (i & 2048) {
          il(
            e,
            t,
            l,
            a
          ), i = t.stateNode;
          try {
            var f = t.memoizedProps, x = f.id, z = f.onPostCommit;
            typeof z == "function" && z(
              x,
              t.alternate === null ? "mount" : "update",
              i.passiveEffectDuration,
              -0
            );
          } catch (q) {
            Qe(t, t.return, q);
          }
        } else
          il(
            e,
            t,
            l,
            a
          );
        break;
      case 31:
        il(
          e,
          t,
          l,
          a
        );
        break;
      case 13:
        il(
          e,
          t,
          l,
          a
        );
        break;
      case 23:
        break;
      case 22:
        f = t.stateNode, x = t.alternate, t.memoizedState !== null ? (n && x !== null && x.memoizedState === null && No(x), f._visibility & 2 ? il(
          e,
          t,
          l,
          a
        ) : Xi(
          e,
          t
        )) : (n && x !== null && x.memoizedState !== null && No(t), f._visibility & 2 ? il(
          e,
          t,
          l,
          a
        ) : (f._visibility |= 2, On(
          e,
          t,
          l,
          a,
          (t.subtreeFlags & 10256) !== 0 || !1
        ))), i & 2048 && _u(x, t);
        break;
      case 24:
        il(
          e,
          t,
          l,
          a
        ), i & 2048 && Mu(t.alternate, t);
        break;
      case 30:
        n && (i = t.alternate, i !== null && (Sl(i.child, !0), Sl(t.child, !0))), il(
          e,
          t,
          l,
          a
        );
        break;
      default:
        il(
          e,
          t,
          l,
          a
        );
    }
  }
  function On(e, t, l, a, n) {
    for (n = n && ((t.subtreeFlags & 10256) !== 0 || !1), t = t.child; t !== null; ) {
      var i = e, f = t, x = l, z = a, q = f.flags;
      switch (f.tag) {
        case 0:
        case 11:
        case 15:
          On(
            i,
            f,
            x,
            z,
            n
          ), qi(8, f);
          break;
        case 23:
          break;
        case 22:
          var Q = f.stateNode;
          f.memoizedState !== null ? Q._visibility & 2 ? On(
            i,
            f,
            x,
            z,
            n
          ) : Xi(
            i,
            f
          ) : (Q._visibility |= 2, On(
            i,
            f,
            x,
            z,
            n
          )), n && q & 2048 && _u(
            f.alternate,
            f
          );
          break;
        case 24:
          On(
            i,
            f,
            x,
            z,
            n
          ), n && q & 2048 && Mu(f.alternate, f);
          break;
        default:
          On(
            i,
            f,
            x,
            z,
            n
          );
      }
      t = t.sibling;
    }
  }
  function Xi(e, t) {
    if (t.subtreeFlags & 10256)
      for (t = t.child; t !== null; ) {
        var l = e, a = t, n = a.flags;
        switch (a.tag) {
          case 22:
            Xi(l, a), n & 2048 && _u(
              a.alternate,
              a
            );
            break;
          case 24:
            Xi(l, a), n & 2048 && Mu(a.alternate, a);
            break;
          default:
            Xi(l, a);
        }
        t = t.sibling;
      }
  }
  var Za = 8192;
  function Ka(e, t, l) {
    if (e.subtreeFlags & Za)
      for (e = e.child; e !== null; )
        mp(
          e,
          t,
          l
        ), e = e.sibling;
  }
  function mp(e, t, l) {
    switch (e.tag) {
      case 26:
        Ka(
          e,
          t,
          l
        ), e.flags & Za && (e.memoizedState !== null ? Ix(
          l,
          dl,
          e.memoizedState,
          e.memoizedProps
        ) : (e = e.stateNode, (t & 335544128) === t && E0(l, e)));
        break;
      case 5:
        Ka(
          e,
          t,
          l
        ), e.flags & Za && (e = e.stateNode, (t & 335544128) === t && E0(l, e));
        break;
      case 3:
      case 4:
        var a = dl;
        dl = Wi(e.stateNode.containerInfo), Ka(
          e,
          t,
          l
        ), dl = a;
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
  function vp(e) {
    var t = e.alternate;
    if (t !== null && (e = t.child, e !== null)) {
      t.child = null;
      do
        t = e.sibling, e.sibling = null, e = t;
      while (e !== null);
    }
  }
  function $i(e) {
    var t = e.deletions;
    if ((e.flags & 16) !== 0) {
      if (t !== null)
        for (var l = 0; l < t.length; l++) {
          var a = t[l];
          mt = a, xp(
            a,
            e
          );
        }
      vp(e);
    }
    if (e.subtreeFlags & 10256)
      for (e = e.child; e !== null; )
        bp(e), e = e.sibling;
  }
  function bp(e) {
    switch (e.tag) {
      case 0:
      case 11:
      case 15:
        $i(e), e.flags & 2048 && ua(9, e, e.return);
        break;
      case 3:
        $i(e);
        break;
      case 12:
        $i(e);
        break;
      case 22:
        var t = e.stateNode;
        e.memoizedState !== null && t._visibility & 2 && (e.return === null || e.return.tag !== 13) ? (t._visibility &= -3, Ro(e)) : $i(e);
        break;
      default:
        $i(e);
    }
  }
  function Ro(e) {
    var t = e.deletions;
    if ((e.flags & 16) !== 0) {
      if (t !== null)
        for (var l = 0; l < t.length; l++) {
          var a = t[l];
          mt = a, xp(
            a,
            e
          );
        }
      vp(e);
    }
    for (e = e.child; e !== null; ) {
      switch (t = e, t.tag) {
        case 0:
        case 11:
        case 15:
          ua(8, t, t.return), Ro(t);
          break;
        case 22:
          l = t.stateNode, l._visibility & 2 && (l._visibility &= -3, Ro(t));
          break;
        default:
          Ro(t);
      }
      e = e.sibling;
    }
  }
  function xp(e, t) {
    for (; mt !== null; ) {
      var l = mt;
      switch (l.tag) {
        case 0:
        case 11:
        case 15:
          ua(8, l, t);
          break;
        case 23:
        case 22:
          if (l.memoizedState !== null && l.memoizedState.cachePool !== null) {
            var a = l.memoizedState.cachePool.pool;
            a != null && a.refCount++;
          }
          break;
        case 24:
          zi(l.memoizedState.cache);
      }
      if (a = l.child, a !== null) a.return = l, mt = a;
      else
        e: for (l = e; mt !== null; ) {
          a = mt;
          var n = a.sibling, i = a.return;
          if (sp(a), a === l) {
            mt = null;
            break e;
          }
          if (n !== null) {
            n.return = i, mt = n;
            break e;
          }
          mt = i;
        }
    }
  }
  var Zb = {
    getCacheForType: function(e) {
      var t = xt(st), l = t.data.get(e);
      return l === void 0 && (l = e(), t.data.set(e, l)), l;
    },
    cacheSignal: function() {
      return xt(st).controller.signal;
    }
  }, Kb = typeof WeakMap == "function" ? WeakMap : Map, Xe = 0, Je = null, De = null, Le = 0, Ve = 0, Qt = null, fa = !1, Dn = !1, zu = !1, Ql = 0, tt = 0, ga = 0, Ja = 0, Oo = 0, Zt = 0, Un = 0, Vi = null, Dt = null, Nu = !1, Do = 0, yp = 0, Uo = 1 / 0, Ho = null, ha = null, Pe = 0, gl = null, Fa = null, Ml = 0, ju = 0, Au = null, wp = null, Hn = null, Ln = null, kn = null, Qi = 0, Lo = null;
  function Kt() {
    return (Xe & 2) !== 0 && Le !== 0 ? Le & -Le : P.T !== null ? qu() : Tf();
  }
  function Sp() {
    if (Zt === 0)
      if ((Le & 536870912) === 0 || Oe) {
        var e = Ar;
        Ar <<= 1, (Ar & 3932160) === 0 && (Ar = 262144), Zt = e;
      } else Zt = 536870912;
    return e = yt.current, e !== null && (e.flags |= 32), Zt;
  }
  function Bn(e, t) {
    if (t != null) {
      var l = e.stateNode, a = l.ref;
      a === null && (a = l.ref = l0(
        Hl(e.memoizedProps, l)
      )), Ln === null && (Ln = []), Ln.push(t.bind(null, a));
    }
  }
  function Ut(e, t, l) {
    (e === Je && (Ve === 2 || Ve === 9) || e.cancelPendingCommit !== null) && (qn(e, 0), pa(
      e,
      Le,
      Zt,
      !1
    )), gi(e, l), ((Xe & 2) === 0 || e !== Je) && (e === Je && ((Xe & 2) === 0 && (Ja |= l), tt === 4 && pa(
      e,
      Le,
      Zt,
      !1
    )), zl(e));
  }
  function Ep(e, t, l) {
    if ((Xe & 6) !== 0) throw Error(c(327));
    var a = !l && (t & 127) === 0 && (t & e.expiredLanes) === 0 || fi(e, t), n = a ? Wb(e, t) : Ru(e, t, !0), i = a;
    do {
      if (n === 0) {
        Dn && !a && pa(e, t, 0, !1);
        break;
      } else {
        if (l = e.current.alternate, i && !Jb(l)) {
          n = Ru(e, t, !1), i = !1;
          continue;
        }
        if (n === 2) {
          if (i = t, e.errorRecoveryDisabledLanes & i)
            var f = 0;
          else
            f = e.pendingLanes & -536870913, f = f !== 0 ? f : f & 536870912 ? 536870912 : 0;
          if (f !== 0) {
            t = f;
            e: {
              var x = e;
              n = Vi;
              var z = x.current.memoizedState.isDehydrated;
              if (z && (qn(x, f).flags |= 256), f = Ru(
                x,
                f,
                !1
              ), f !== 2 && f !== 6) {
                if (zu && !z) {
                  x.errorRecoveryDisabledLanes |= i, Ja |= i, n = 4;
                  break e;
                }
                i = Dt, Dt = n, i !== null && (Dt === null ? Dt = i : Dt.push.apply(
                  Dt,
                  i
                ));
              }
              n = f;
            }
            if (i = !1, n !== 2) continue;
          }
        }
        if (n === 1) {
          qn(e, 0), pa(e, t, 0, !0);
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
              pa(
                a,
                t,
                Zt,
                !fa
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
            if (pa(
              a,
              t,
              Zt,
              !fa
            ), Rr(a, 0, !0) !== 0) break e;
            Ml = t, a.timeoutHandle = Wu(
              Tp.bind(
                null,
                a,
                l,
                Dt,
                Ho,
                Nu,
                t,
                Zt,
                Ja,
                Un,
                fa,
                i,
                "Throttled",
                -0,
                0
              ),
              n
            );
            break e;
          }
          Tp(
            a,
            l,
            Dt,
            Ho,
            Nu,
            t,
            Zt,
            Ja,
            Un,
            fa,
            i,
            null,
            -0,
            0
          );
        }
      }
      break;
    } while (!0);
    zl(e);
  }
  function Tp(e, t, l, a, n, i, f, x, z, q, Q, ae, L, $) {
    e.timeoutHandle = -1;
    var fe = t.subtreeFlags, ve = (i & 335544064) === i;
    if (ae = null, (ve || fe & 8192 || (fe & 16785408) === 16785408) && (ae = {
      stylesheets: null,
      count: 0,
      imgCount: 0,
      imgBytes: 0,
      suspenseyImages: [],
      waitingForImages: !0,
      waitingForViewTransition: !1,
      unsuspend: vl
    }, Vt = null, mp(
      t,
      i,
      ae
    ), ve && (fe = ae, ve = e.containerInfo, ve = (ve.nodeType === 9 ? ve : ve.ownerDocument).__reactViewTransition, ve != null && (fe.count++, fe.waitingForViewTransition = !0, fe = er.bind(fe), ve.finished.then(fe, fe))), fe = (i & 62914560) === i ? Do - Bt() : (i & 4194048) === i ? yp - Bt() : 0, fe = Px(
      ae,
      fe
    ), fe !== null)) {
      Ml = i, e.cancelPendingCommit = fe(
        Rp.bind(
          null,
          e,
          t,
          i,
          l,
          a,
          n,
          f,
          x,
          z,
          q,
          Q,
          ae,
          null,
          L,
          $
        )
      ), pa(e, i, f, !q);
      return;
    }
    Rp(
      e,
      t,
      i,
      l,
      a,
      n,
      f,
      x,
      z,
      q,
      Q,
      ae
    );
  }
  function Jb(e) {
    for (var t = e; ; ) {
      var l = t.tag;
      if ((l === 0 || l === 11 || l === 15) && t.flags & 16384 && (l = t.updateQueue, l !== null && (l = l.stores, l !== null)))
        for (var a = 0; a < l.length; a++) {
          var n = l[a], i = n.getSnapshot;
          n = n.value;
          try {
            if (!Xt(i(), n)) return !1;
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
  function pa(e, t, l, a) {
    t = xf(e, t), t &= ~Oo, t &= ~Ja, e.suspendedLanes |= t, e.pingedLanes &= ~t, a && (e.warmLanes |= t), a = e.expirationTimes;
    for (var n = t; 0 < n; ) {
      var i = 31 - Gt(n), f = 1 << i;
      a[i] = -1, n &= ~f;
    }
    l !== 0 && wf(e, l, t);
  }
  function ko() {
    return (Xe & 6) === 0 ? (Zi(0), !1) : !0;
  }
  function Cu() {
    if (De !== null) {
      if (Ve === 0)
        var e = De.return;
      else
        e = De, ql = La = null, Bc(e), Mn = null, Ai = 0, e = De;
      for (; e !== null; )
        Zh(e.alternate, e), e = e.return;
      De = null;
    }
  }
  function qn(e, t) {
    var l = e.timeoutHandle;
    return l !== -1 && (e.timeoutHandle = -1, xx(l)), l = e.cancelPendingCommit, l !== null && (e.cancelPendingCommit = null, l()), Ml = 0, Cu(), Je = e, De = l = kl(e.current, null), Le = t, Ve = 0, Qt = null, fa = !1, Dn = fi(e, t), zu = !1, Un = Zt = Oo = Ja = ga = tt = 0, Dt = Vi = null, Nu = !1, Ql = xf(e, t), Vr(), l;
  }
  function _p(e, t) {
    je = null, P.H = vo, t === _n || t === lo ? (t = Rg(), Ve = 3) : t === Mc ? (t = Rg(), Ve = 4) : Ve = t === eu ? 8 : t !== null && typeof t == "object" && typeof t.then == "function" ? 6 : 1, Qt = t, De === null && (tt = 1, bo(
      e,
      tl(t, e.current)
    ));
  }
  function Mp() {
    var e = yt.current;
    return e === null ? !0 : (Le & 4194048) === Le ? _t === null : (Le & 62914560) === Le || (Le & 536870912) !== 0 ? e === _t : !1;
  }
  function zp() {
    var e = P.H;
    return P.H = vo, e === null ? vo : e;
  }
  function Np() {
    var e = P.A;
    return P.A = Zb, e;
  }
  function Bo() {
    tt = 4, fa || (Le & 4194048) !== Le && yt.current !== null || (Dn = !0), (ga & 134217727) === 0 && (Ja & 134217727) === 0 || Je === null || pa(
      Je,
      Le,
      Zt,
      !1
    );
  }
  function Ru(e, t, l) {
    var a = Xe;
    Xe |= 2;
    var n = zp(), i = Np();
    (Je !== e || Le !== t) && (Ho = null, qn(e, t)), t = !1;
    var f = tt;
    e: do
      try {
        if (Ve !== 0 && De !== null) {
          var x = De, z = Qt;
          switch (Ve) {
            case 8:
              Cu(), f = 6;
              break e;
            case 3:
            case 2:
            case 9:
            case 6:
              yt.current === null && (t = !0);
              var q = Ve;
              if (Ve = 0, Qt = null, Gn(e, x, z, q), l && Dn) {
                f = 0;
                break e;
              }
              break;
            default:
              q = Ve, Ve = 0, Qt = null, Gn(e, x, z, q);
          }
        }
        Fb(), f = tt;
        break;
      } catch (Q) {
        _p(e, Q);
      }
    while (!0);
    return t && e.shellSuspendCounter++, ql = La = null, Xe = a, P.H = n, P.A = i, De === null && (Je = null, Le = 0, Vr()), f;
  }
  function Fb() {
    for (; De !== null; ) jp(De);
  }
  function Wb(e, t) {
    var l = Xe;
    Xe |= 2;
    var a = zp(), n = Np();
    Je !== e || Le !== t ? (Ho = null, Uo = Bt() + 500, qn(e, t)) : Dn = fi(
      e,
      t
    );
    e: do
      try {
        if (Ve !== 0 && De !== null) {
          t = De;
          var i = Qt;
          t: switch (Ve) {
            case 1:
              Ve = 0, Qt = null, Gn(e, t, i, 1);
              break;
            case 2:
            case 9:
              if (Ag(i)) {
                Ve = 0, Qt = null, Ap(t);
                break;
              }
              t = function() {
                Ve !== 2 && Ve !== 9 || Je !== e || (Ve = 7), zl(e);
              }, i.then(t, t);
              break e;
            case 3:
              Ve = 7;
              break e;
            case 4:
              Ve = 5;
              break e;
            case 7:
              Ag(i) ? (Ve = 0, Qt = null, Ap(t)) : (Ve = 0, Qt = null, Gn(e, t, i, 7));
              break;
            case 5:
              var f = null;
              switch (De.tag) {
                case 26:
                  f = De.memoizedState;
                case 5:
                case 27:
                  var x = De;
                  if (f ? w0(f) : x.stateNode.complete) {
                    Ve = 0, Qt = null;
                    var z = x.sibling;
                    if (z !== null) De = z;
                    else {
                      var q = x.return;
                      q !== null ? (De = q, qo(q)) : De = null;
                    }
                    break t;
                  }
              }
              Ve = 0, Qt = null, Gn(e, t, i, 5);
              break;
            case 6:
              Ve = 0, Qt = null, Gn(e, t, i, 6);
              break;
            case 8:
              Cu(), tt = 6;
              break e;
            default:
              throw Error(c(462));
          }
        }
        Ib();
        break;
      } catch (Q) {
        _p(e, Q);
      }
    while (!0);
    return ql = La = null, P.H = a, P.A = n, Xe = l, De !== null ? 0 : (Je = null, Le = 0, Vr(), tt);
  }
  function Ib() {
    for (; De !== null && !pv(); )
      jp(De);
  }
  function jp(e) {
    var t = Vh(e.alternate, e, Ql);
    e.memoizedProps = e.pendingProps, t === null ? qo(e) : De = t;
  }
  function Ap(e) {
    var t = e, l = t.alternate;
    switch (t.tag) {
      case 15:
      case 0:
        t = kh(
          l,
          t,
          t.pendingProps,
          t.type,
          void 0,
          Le
        );
        break;
      case 11:
        t = kh(
          l,
          t,
          t.pendingProps,
          t.type.render,
          t.ref,
          Le
        );
        break;
      case 5:
        Bc(t);
        var a = t;
        a === ht && (Oe ? (Wr(a), a.tag === 5 && a.stateNode != null && (Fe = a.stateNode)) : (Wr(a), Oe = !0));
      default:
        Zh(l, t), t = De = xg(t, Ql), t = Vh(l, t, Ql);
    }
    e.memoizedProps = e.pendingProps, t === null ? qo(e) : De = t;
  }
  function Gn(e, t, l, a) {
    ql = La = null, Bc(t), Mn = null, Ai = 0;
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
          tl(l, e.current)
        ), De = null;
        return;
      }
    } catch (i) {
      if (n !== null) throw De = n, i;
      tt = 1, bo(
        e,
        tl(l, e.current)
      ), De = null;
      return;
    }
    t.flags & 32768 ? (Oe || a === 1 ? e = !0 : Dn || (Le & 536870912) !== 0 ? e = !1 : (fa = e = !0, (a === 2 || a === 9 || a === 3 || a === 6) && (a = yt.current, a !== null && a.tag === 13 && (a.flags |= 16384))), Cp(t, e)) : qo(t);
  }
  function qo(e) {
    var t = e;
    do {
      if ((t.flags & 32768) !== 0) {
        Cp(
          t,
          fa
        );
        return;
      }
      e = t.return;
      var l = Xb(
        t.alternate,
        t,
        Ql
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
  function Cp(e, t) {
    do {
      var l = $b(e.alternate, e);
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
  function Rp(e, t, l, a, n, i, f, x, z, q, Q, ae) {
    e.cancelPendingCommit = null;
    do
      Go();
    while (Pe !== 0);
    if ((Xe & 6) !== 0) throw Error(c(327));
    if (t !== null) {
      if (t === e.current) throw Error(c(177));
      e === Je && (De = Je = null, Le = 0), Fa = t, gl = e, Ml = l, Au = n, wp = a, Pb(
        e,
        t,
        l,
        f,
        x,
        z,
        ae
      );
    }
  }
  function Pb(e, t, l, a, n, i, f) {
    var x = t.lanes | t.childLanes;
    if (ju = x, x |= gc, _v(
      e,
      l,
      x,
      a,
      n,
      i
    ), Ln = null, (l & 335544064) === l ? (kn = zb(e), a = 10262) : (kn = null, a = 10256), (t.subtreeFlags & a) !== 0 || (t.flags & a) !== 0 ? (e.callbackNode = null, e.callbackPriority = 0, ix(Nr, function() {
      return Hu(), null;
    })) : (e.callbackNode = null, e.callbackPriority = 0), Mo = !1, a = (t.flags & 13878) !== 0, (t.subtreeFlags & 13878) !== 0 || a) {
      a = P.T, P.T = null, n = ce.p, ce.p = 2, i = Xe, Xe |= 4;
      try {
        Vb(e, t, l);
      } finally {
        Xe = i, ce.p = n, P.T = a;
      }
    }
    Pe = 1, Mo ? Hn = _x(
      f,
      e.containerInfo,
      kn,
      Ou,
      Du,
      tx,
      Uu,
      Hu,
      ex
    ) : (Ou(), Du(), Uu());
  }
  function ex(e) {
    if (Pe !== 0) {
      var t = gl.onRecoverableError;
      t(e, { componentStack: null });
    }
  }
  function tx() {
    Pe === 3 && (Pe = 0, hp(Fa, gl), Pe = 4);
  }
  function Ou() {
    if (Pe === 1) {
      Pe = 0;
      var e = gl, t = Fa, l = Ml, a = (t.flags & 13878) !== 0;
      if ((t.subtreeFlags & 13878) !== 0 || a) {
        a = P.T, P.T = null;
        var n = ce.p;
        ce.p = 2;
        var i = Xe;
        Xe |= 4;
        try {
          Yi = jo = !1, fp(t, e, l), l = Ku;
          var f = cg(e.containerInfo), x = l.focusedElem, z = l.selectionRange;
          if (f !== x && x && x.ownerDocument && sg(
            x.ownerDocument.documentElement,
            x
          )) {
            if (z !== null && sc(x)) {
              var q = z.start, Q = z.end;
              if (Q === void 0 && (Q = q), "selectionStart" in x)
                x.selectionStart = q, x.selectionEnd = Math.min(
                  Q,
                  x.value.length
                );
              else {
                var ae = x.ownerDocument || document, L = ae && ae.defaultView || window;
                if (L.getSelection) {
                  var $ = L.getSelection(), fe = x.textContent.length, ve = Math.min(z.start, fe), Ae = z.end === void 0 ? ve : Math.min(z.end, fe);
                  !$.extend && ve > Ae && (f = Ae, Ae = ve, ve = f);
                  var B = og(
                    x,
                    ve
                  ), U = og(
                    x,
                    Ae
                  );
                  if (B && U && ($.rangeCount !== 1 || $.anchorNode !== B.node || $.anchorOffset !== B.offset || $.focusNode !== U.node || $.focusOffset !== U.offset)) {
                    var X = ae.createRange();
                    X.setStart(B.node, B.offset), $.removeAllRanges(), ve > Ae ? ($.addRange(X), $.extend(U.node, U.offset)) : (X.setEnd(U.node, U.offset), $.addRange(X));
                  }
                }
              }
            }
            for (ae = [], $ = x; $ = $.parentNode; )
              $.nodeType === 1 && ae.push({
                element: $,
                left: $.scrollLeft,
                top: $.scrollTop
              });
            for (typeof x.focus == "function" && x.focus(), x = 0; x < ae.length; x++) {
              var te = ae[x];
              te.element.scrollLeft = te.left, te.element.scrollTop = te.top;
            }
          }
          Jn = !!Zu, Ku = Zu = null;
        } finally {
          Xe = i, ce.p = n, P.T = a;
        }
      }
      e.current = t, Pe = 2;
    }
  }
  function Du() {
    if (Pe === 2) {
      Pe = 0;
      var e = gl, t = Fa, l = (t.flags & 8772) !== 0;
      if ((t.subtreeFlags & 8772) !== 0 || l) {
        l = P.T, P.T = null;
        var a = ce.p;
        ce.p = 2;
        var n = Xe;
        Xe |= 4;
        try {
          rp(e, t.alternate, t);
        } finally {
          Xe = n, ce.p = a, P.T = l;
        }
      }
      Pe = 3;
    }
  }
  function Uu() {
    if (Pe === 4 || Pe === 3) {
      Pe = 0;
      var e = Hn;
      Hn = null, mv();
      var t = gl, l = Fa, a = Ml, n = wp, i = (a & 335544064) === a ? 10262 : 10256;
      if ((l.subtreeFlags & i) !== 0 || (l.flags & i) !== 0 ? Pe = 5 : (Pe = 0, Fa = gl = null, Op(t, t.pendingLanes)), i = t.pendingLanes, i === 0 && (ha = null), $s(a), l = l.stateNode, qt && typeof qt.onCommitFiberRoot == "function")
        try {
          qt.onCommitFiberRoot(
            di,
            l,
            void 0,
            (l.current.flags & 128) === 128
          );
        } catch {
        }
      if (n !== null) {
        l = P.T, i = ce.p, ce.p = 2, P.T = null;
        try {
          for (var f = t.onRecoverableError, x = 0; x < n.length; x++) {
            var z = n[x];
            f(z.value, {
              componentStack: z.stack
            });
          }
        } finally {
          P.T = l, ce.p = i;
        }
      }
      if (n = Ln, f = kn, kn = null, n !== null && (Ln = null, f === null && (f = []), e !== null))
        for (z = 0; z < n.length; z++)
          l = (0, n[z])(
            f
          ), l !== void 0 && e.finished.finally(l);
      (Ml & 3) !== 0 && Go(), zl(t), i = t.pendingLanes, (a & 261930) !== 0 && (i & 42) !== 0 ? t === Lo ? Qi++ : (Qi = 0, Lo = t) : (Qi = 0, Lo = null), Zi(0);
    }
  }
  function Op(e, t) {
    (e.pooledCacheLanes &= t) === 0 && (t = e.pooledCache, t != null && (e.pooledCache = null, zi(t)));
  }
  function Go() {
    return Hn !== null && (Hn.skipTransition(), Hn = null), Ou(), Du(), Uu(), Hu();
  }
  function Hu() {
    if (Pe !== 5) return !1;
    var e = gl, t = ju;
    ju = 0;
    var l = $s(Ml), a = P.T, n = ce.p;
    try {
      ce.p = 32 > l ? 32 : l, P.T = null, l = Au, Au = null;
      var i = gl, f = Ml;
      if (Pe = 0, Fa = gl = null, Ml = 0, (Xe & 6) !== 0) throw Error(c(331));
      var x = Xe;
      if (Xe |= 4, bp(i.current), pp(
        i,
        i.current,
        f,
        l
      ), Xe = x, Zi(0, !1), qt && typeof qt.onPostCommitFiberRoot == "function")
        try {
          qt.onPostCommitFiberRoot(di, i);
        } catch {
        }
      return !0;
    } finally {
      ce.p = n, P.T = a, Op(e, t);
    }
  }
  function Dp(e, t, l) {
    t = tl(l, t), t = Pc(e.stateNode, t, 2), e = ra(e, t, 2), e !== null && (gi(e, 2), zl(e));
  }
  function Qe(e, t, l) {
    if (e.tag === 3)
      Dp(e, e, l);
    else
      for (; t !== null; ) {
        if (t.tag === 3) {
          Dp(
            t,
            e,
            l
          );
          break;
        } else if (t.tag === 1) {
          var a = t.stateNode;
          if (typeof t.type.getDerivedStateFromError == "function" || typeof a.componentDidCatch == "function" && (ha === null || !ha.has(a))) {
            e = tl(l, e), l = Ah(2), a = ra(t, l, 2), a !== null && (Ch(
              l,
              a,
              t,
              e
            ), gi(a, 2), zl(a));
            break;
          }
        }
        t = t.return;
      }
  }
  function Lu(e, t, l) {
    var a = e.pingCache;
    if (a === null) {
      a = e.pingCache = new Kb();
      var n = /* @__PURE__ */ new Set();
      a.set(t, n);
    } else
      n = a.get(t), n === void 0 && (n = /* @__PURE__ */ new Set(), a.set(t, n));
    n.has(l) || (zu = !0, n.add(l), e = lx.bind(null, e, t, l), t.then(e, e));
  }
  function lx(e, t, l) {
    var a = e.pingCache;
    a !== null && a.delete(t), e.pingedLanes |= e.suspendedLanes & l, e.warmLanes &= ~l, Je === e && (Le & l) === l && ((tt === 4 || tt === 3 && (Le & 62914560) === Le && 300 > Bt() - Do) && (Xe & 2) === 0 ? qn(e, 0) : Oo |= l, Un === Le && (Un = 0)), zl(e);
  }
  function Up(e, t) {
    t === 0 && (t = yf()), e = Da(e, t), e !== null && (gi(e, t), zl(e));
  }
  function ax(e) {
    var t = e.memoizedState, l = 0;
    t !== null && (l = t.retryLane), Up(e, l);
  }
  function nx(e, t) {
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
    a !== null && a.delete(t), Up(e, l);
  }
  function ix(e, t) {
    return on(e, t);
  }
  var Yn = null, Xn = null, ku = !1, Yo = !1, Bu = !1, ma = 0;
  function zl(e) {
    e !== Xn && e.next === null && (Xn === null ? Yn = Xn = e : Xn = Xn.next = e), Yo = !0, ku || (ku = !0, ox());
  }
  function Zi(e, t) {
    if (!Bu && Yo) {
      Bu = !0;
      do
        for (var l = !1, a = Yn; a !== null; ) {
          if (e !== 0) {
            var n = a.pendingLanes;
            if (n === 0) var i = 0;
            else {
              var f = a.suspendedLanes, x = a.pingedLanes;
              i = (1 << 31 - Gt(42 | e) + 1) - 1, i &= n & ~(f & ~x), i = i & 201326741 ? i & 201326741 | 1 : i ? i | 2 : 0;
            }
            i !== 0 && (l = !0, Bp(a, i));
          } else
            i = Le, i = Rr(
              a,
              a === Je ? i : 0,
              a.cancelPendingCommit !== null || a.timeoutHandle !== -1
            ), (i & 3) === 0 || fi(a, i) || (l = !0, Bp(a, i));
          a = a.next;
        }
      while (l);
      Bu = !1;
    }
  }
  function rx() {
    Hp();
  }
  function Hp() {
    Yo = ku = !1;
    var e = 0;
    ma !== 0 && bx() && (e = ma);
    for (var t = Bt(), l = null, a = Yn; a !== null; ) {
      var n = a.next, i = Lp(a, t);
      i === 0 ? (a.next = null, l === null ? Yn = n : l.next = n, n === null && (Xn = l)) : (l = a, (e !== 0 || (i & 3) !== 0) && (Yo = !0)), a = n;
    }
    Pe !== 0 && Pe !== 5 || Zi(e), ma !== 0 && (ma = 0);
  }
  function Lp(e, t) {
    for (var l = e.suspendedLanes, a = e.pingedLanes, n = e.expirationTimes, i = e.pendingLanes & -62914561; 0 < i; ) {
      var f = 31 - Gt(i), x = 1 << f, z = n[f];
      z === -1 ? ((x & l) === 0 || (x & a) !== 0) && (n[f] = Tv(x, t)) : z <= t && (e.expiredLanes |= x), i &= ~x;
    }
    if (t = Je, l = Le, l = Rr(
      e,
      e === t ? l : 0,
      e.cancelPendingCommit !== null || e.timeoutHandle !== -1
    ), a = e.callbackNode, l === 0 || e === t && (Ve === 2 || Ve === 9) || e.cancelPendingCommit !== null)
      return a !== null && a !== null && Gs(a), e.callbackNode = null, e.callbackPriority = 0;
    if ((l & 3) === 0 || fi(e, l)) {
      if (t = l & -l, t === e.callbackPriority) return t;
      switch (a !== null && Gs(a), $s(l)) {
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
      return a = kp.bind(null, e), l = on(l, a), e.callbackPriority = t, e.callbackNode = l, t;
    }
    return a !== null && a !== null && Gs(a), e.callbackPriority = 2, e.callbackNode = null, 2;
  }
  function kp(e, t) {
    if (Pe !== 0 && Pe !== 5)
      return e.callbackNode = null, e.callbackPriority = 0, null;
    var l = e.callbackNode;
    if (Go() && e.callbackNode !== l)
      return null;
    var a = Le;
    return a = Rr(
      e,
      e === Je ? a : 0,
      e.cancelPendingCommit !== null || e.timeoutHandle !== -1
    ), a === 0 ? null : (Ep(e, a, t), Lp(e, Bt()), e.callbackNode != null && e.callbackNode === l ? kp.bind(null, e) : null);
  }
  function Bp(e, t) {
    if (Go()) return null;
    Ep(e, t, !0);
  }
  function ox() {
    yx(function() {
      (Xe & 6) !== 0 ? on(
        mf,
        rx
      ) : Hp();
    });
  }
  function qu() {
    if (ma === 0) {
      var e = qa;
      e === 0 && (e = jr, jr <<= 1, (jr & 261888) === 0 && (jr = 256)), ma = e;
    }
    return ma;
  }
  function qp(e) {
    return e == null || typeof e == "symbol" || typeof e == "boolean" ? null : typeof e == "function" ? e : Lr(e);
  }
  function sx(e, t, l, a, n) {
    if (t === "submit" && l && l.stateNode === n) {
      var i = qp(
        (n[At] || null).action
      ), f = a.submitter;
      f && (t = (t = f[At] || null) ? qp(t.formAction) : f.getAttribute("formAction"), t !== null && (i = t, f = null));
      var x = new Gr(
        "action",
        "action",
        null,
        a,
        n
      );
      e.push({
        event: x,
        listeners: [
          {
            instance: null,
            listener: function() {
              if (a.defaultPrevented) {
                if (ma !== 0) {
                  var z = new FormData(n, f);
                  Kc(
                    l,
                    {
                      pending: !0,
                      data: z,
                      method: n.method,
                      action: i
                    },
                    null,
                    z
                  );
                }
              } else
                typeof i == "function" && (x.preventDefault(), z = new FormData(n, f), Kc(
                  l,
                  {
                    pending: !0,
                    data: z,
                    method: n.method,
                    action: i
                  },
                  i,
                  z
                ));
            },
            currentTarget: n
          }
        ]
      });
    }
  }
  for (var Gu = 0; Gu < fc.length; Gu++) {
    var Yu = fc[Gu], cx = Yu.toLowerCase(), ux = Yu[0].toUpperCase() + Yu.slice(1);
    cl(
      cx,
      "on" + ux
    );
  }
  cl(fg, "onAnimationEnd"), cl(gg, "onAnimationIteration"), cl(hg, "onAnimationStart"), cl("dblclick", "onDoubleClick"), cl("focusin", "onFocus"), cl("focusout", "onBlur"), cl(xb, "onTransitionRun"), cl(yb, "onTransitionStart"), cl(wb, "onTransitionCancel"), cl(pg, "onTransitionEnd"), dn("onMouseEnter", ["mouseout", "mouseover"]), dn("onMouseLeave", ["mouseout", "mouseover"]), dn("onPointerEnter", ["pointerout", "pointerover"]), dn("onPointerLeave", ["pointerout", "pointerover"]), Ca(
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
  var Ki = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(
    " "
  ), dx = new Set(
    "beforetoggle cancel close invalid load scroll scrollend toggle".split(" ").concat(Ki)
  );
  function Gp(e, t) {
    t = (t & 4) !== 0;
    for (var l = 0; l < e.length; l++) {
      var a = e[l], n = a.event;
      a = a.listeners;
      e: {
        var i = void 0;
        if (t)
          for (var f = a.length - 1; 0 <= f; f--) {
            var x = a[f], z = x.instance, q = x.currentTarget;
            if (x = x.listener, z !== i && n.isPropagationStopped())
              break e;
            i = x, n.currentTarget = q;
            try {
              i(n);
            } catch (Q) {
              $r(Q);
            }
            n.currentTarget = null, i = z;
          }
        else
          for (f = 0; f < a.length; f++) {
            if (x = a[f], z = x.instance, q = x.currentTarget, x = x.listener, z !== i && n.isPropagationStopped())
              break e;
            i = x, n.currentTarget = q;
            try {
              i(n);
            } catch (Q) {
              $r(Q);
            }
            n.currentTarget = null, i = z;
          }
      }
    }
  }
  function Ue(e, t) {
    var l = t[Mf];
    l === void 0 && (l = t[Mf] = /* @__PURE__ */ new Set());
    var a = e + "__bubble";
    l.has(a) || (Yp(t, e, 2, !1), l.add(a));
  }
  function Xu(e, t, l) {
    var a = 0;
    t && (a |= 4), Yp(
      l,
      e,
      a,
      t
    );
  }
  var Xo = "_reactListening" + Math.random().toString(36).slice(2);
  function $u(e) {
    if (!e[Xo]) {
      e[Xo] = !0, jf.forEach(function(l) {
        l !== "selectionchange" && (dx.has(l) || Xu(l, !1, e), Xu(l, !0, e));
      });
      var t = e.nodeType === 9 ? e : e.ownerDocument;
      t === null || t[Xo] || (t[Xo] = !0, Xu("selectionchange", !1, t));
    }
  }
  function Yp(e, t, l, a) {
    switch (C0(t)) {
      case 2:
        var n = ay;
        break;
      case 8:
        n = ny;
        break;
      default:
        n = ud;
    }
    l = n.bind(
      null,
      t,
      l,
      e
    ), n = void 0, !Is || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (n = !0), a ? n !== void 0 ? e.addEventListener(t, l, {
      capture: !0,
      passive: n
    }) : e.addEventListener(t, l, !0) : n !== void 0 ? e.addEventListener(t, l, {
      passive: n
    }) : e.addEventListener(t, l, !1);
  }
  function Vu(e, t, l, a, n) {
    var i = a;
    if ((t & 1) === 0 && (t & 2) === 0 && a !== null)
      e: for (; ; ) {
        if (a === null) return;
        var f = a.tag;
        if (f === 3 || f === 4) {
          var x = a.stateNode.containerInfo;
          if (x === n) break;
          if (f === 4)
            for (f = a.return; f !== null; ) {
              var z = f.tag;
              if ((z === 3 || z === 4) && f.stateNode.containerInfo === n)
                return;
              f = f.return;
            }
          for (; x !== null; ) {
            if (f = Aa(x), f === null) return;
            if (z = f.tag, z === 5 || z === 6 || z === 26 || z === 27) {
              a = i = f;
              continue e;
            }
            x = x.parentNode;
          }
        }
        a = a.return;
      }
    Yf(function() {
      var q = i, Q = Fs(l), ae = [];
      e: {
        var L = mg.get(e);
        if (L !== void 0) {
          var $ = Gr, fe = e;
          switch (e) {
            case "keypress":
              if (Br(l) === 0) break e;
            case "keydown":
            case "keyup":
              $ = Jv;
              break;
            case "focusin":
              fe = "focus", $ = lc;
              break;
            case "focusout":
              fe = "blur", $ = lc;
              break;
            case "beforeblur":
            case "afterblur":
              $ = lc;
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
              $ = Vf;
              break;
            case "drag":
            case "dragend":
            case "dragenter":
            case "dragexit":
            case "dragleave":
            case "dragover":
            case "dragstart":
            case "drop":
              $ = Lv;
              break;
            case "touchcancel":
            case "touchend":
            case "touchmove":
            case "touchstart":
              $ = eb;
              break;
            case fg:
            case gg:
            case hg:
              $ = qv;
              break;
            case pg:
              $ = lb;
              break;
            case "scroll":
            case "scrollend":
              $ = Uv;
              break;
            case "wheel":
              $ = nb;
              break;
            case "copy":
            case "cut":
            case "paste":
              $ = Yv;
              break;
            case "gotpointercapture":
            case "lostpointercapture":
            case "pointercancel":
            case "pointerdown":
            case "pointermove":
            case "pointerout":
            case "pointerover":
            case "pointerup":
              $ = Zf;
              break;
            case "submit":
              $ = Iv;
              break;
            case "toggle":
            case "beforetoggle":
              $ = rb;
          }
          var ve = (t & 4) !== 0, Ae = !ve && (e === "scroll" || e === "scrollend"), B = ve ? L !== null ? L + "Capture" : null : L;
          ve = [];
          for (var U = q, X; U !== null; ) {
            var te = U;
            if (X = te.stateNode, te = te.tag, te !== 5 && te !== 26 && te !== 27 || X === null || B === null || (te = mi(U, B), te != null && ve.push(
              Ji(U, te, X)
            )), Ae) break;
            U = U.return;
          }
          0 < ve.length && (L = new $(
            L,
            fe,
            null,
            l,
            Q
          ), ae.push({ event: L, listeners: ve }));
        }
      }
      if ((t & 7) === 0) {
        e: {
          if ($ = e === "mouseover" || e === "pointerover", L = e === "mouseout" || e === "pointerout", $ && l !== Js && (fe = l.relatedTarget || l.fromElement) && (Aa(fe) || fe[sn]))
            break e;
          (L || $) && (fe = Q.window === Q ? Q : ($ = Q.ownerDocument) ? $.defaultView || $.parentWindow : window, L ? ($ = l.relatedTarget || l.toElement, L = q, $ = $ ? Aa($) : null, $ !== null && (Ae = g($), ve = $.tag, $ !== Ae || ve !== 5 && ve !== 27 && ve !== 6) && ($ = null)) : (L = null, $ = q), L !== $ && (ve = Vf, te = "onMouseLeave", B = "onMouseEnter", U = "mouse", (e === "pointerout" || e === "pointerover") && (ve = Zf, te = "onPointerLeave", B = "onPointerEnter", U = "pointer"), Ae = L == null ? fe : pi(L), X = $ == null ? fe : pi($), fe = new ve(
            te,
            U + "leave",
            L,
            l,
            Q
          ), fe.target = Ae, fe.relatedTarget = X, te = null, Aa(Q) === q && (ve = new ve(
            B,
            U + "enter",
            $,
            l,
            Q
          ), ve.target = X, ve.relatedTarget = Ae, te = ve), Ae = te, ve = L && $ ? A(
            L,
            $,
            fx
          ) : null, L !== null && Xp(
            ae,
            fe,
            L,
            ve,
            !1
          ), $ !== null && Ae !== null && Xp(
            ae,
            Ae,
            $,
            ve,
            !0
          )));
        }
        e: {
          if (L = q ? pi(q) : window, $ = L.nodeName && L.nodeName.toLowerCase(), $ === "select" || $ === "input" && L.type === "file")
            var pe = tg;
          else if (Pf(L))
            if (lg)
              pe = mb;
            else {
              pe = hb;
              var ke = gb;
            }
          else
            $ = L.nodeName, !$ || $.toLowerCase() !== "input" || L.type !== "checkbox" && L.type !== "radio" ? q && Ks(q.elementType) && (pe = tg) : pe = pb;
          if (pe && (pe = pe(e, q))) {
            eg(
              ae,
              pe,
              l,
              Q
            );
            break e;
          }
          ke && ke(e, L, q);
        }
        switch (ke = q ? pi(q) : window, e) {
          case "focusin":
            (Pf(ke) || ke.contentEditable === "true") && (vn = ke, cc = q, Ti = null);
            break;
          case "focusout":
            Ti = cc = vn = null;
            break;
          case "mousedown":
            uc = !0;
            break;
          case "contextmenu":
          case "mouseup":
          case "dragend":
            uc = !1, ug(ae, l, Q);
            break;
          case "selectionchange":
            if (bb) break;
          case "keydown":
          case "keyup":
            ug(ae, l, Q);
        }
        var ye;
        if (nc)
          e: {
            switch (e) {
              case "compositionstart":
                var Ee = "onCompositionStart";
                break e;
              case "compositionend":
                Ee = "onCompositionEnd";
                break e;
              case "compositionupdate":
                Ee = "onCompositionUpdate";
                break e;
            }
            Ee = void 0;
          }
        else
          mn ? Wf(e, l) && (Ee = "onCompositionEnd") : e === "keydown" && l.keyCode === 229 && (Ee = "onCompositionStart");
        Ee && (Kf && l.locale !== "ko" && (mn || Ee !== "onCompositionStart" ? Ee === "onCompositionEnd" && mn && (ye = Xf()) : (Wl = Q, Ps = "value" in Wl ? Wl.value : Wl.textContent, mn = !0)), ke = $o(q, Ee), 0 < ke.length && (Ee = new Qf(
          Ee,
          e,
          null,
          l,
          Q
        ), ae.push({ event: Ee, listeners: ke }), ye ? Ee.data = ye : (ye = If(l), ye !== null && (Ee.data = ye)))), (ye = sb ? cb(e, l) : ub(e, l)) && (Ee = $o(q, "onBeforeInput"), 0 < Ee.length && (ke = new Qf(
          "onBeforeInput",
          "beforeinput",
          null,
          l,
          Q
        ), ae.push({
          event: ke,
          listeners: Ee
        }), ke.data = ye)), sx(
          ae,
          e,
          q,
          l,
          Q
        );
      }
      Gp(ae, t);
    });
  }
  function Ji(e, t, l) {
    return {
      instance: e,
      listener: t,
      currentTarget: l
    };
  }
  function $o(e, t) {
    for (var l = t + "Capture", a = []; e !== null; ) {
      var n = e, i = n.stateNode;
      if (n = n.tag, n !== 5 && n !== 26 && n !== 27 || i === null || (n = mi(e, l), n != null && a.unshift(
        Ji(e, n, i)
      ), n = mi(e, t), n != null && a.push(
        Ji(e, n, i)
      )), e.tag === 3) return a;
      e = e.return;
    }
    return [];
  }
  function fx(e) {
    if (e === null) return null;
    do
      e = e.return;
    while (e && e.tag !== 5 && e.tag !== 27);
    return e || null;
  }
  function Xp(e, t, l, a, n) {
    for (var i = t._reactName, f = []; l !== null && l !== a; ) {
      var x = l, z = x.alternate, q = x.stateNode;
      if (x = x.tag, z !== null && z === a) break;
      x !== 5 && x !== 26 && x !== 27 || q === null || (z = q, n ? (q = mi(l, i), q != null && f.unshift(
        Ji(l, q, z)
      )) : n || (q = mi(l, i), q != null && f.push(
        Ji(l, q, z)
      ))), l = l.return;
    }
    f.length !== 0 && e.push({ event: t, listeners: f });
  }
  var gx = /\r\n?/g, hx = /\u0000|\uFFFD/g;
  function $p(e) {
    return (typeof e == "string" ? e : "" + e).replace(gx, `
`).replace(hx, "");
  }
  function Vp(e, t) {
    return t = $p(t), $p(e) === t;
  }
  function Ze(e, t, l, a, n, i) {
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
          typeof i == "function" && (l === "formAction" ? (t !== "input" && Ze(e, t, "name", n.name, n, null), Ze(
            e,
            t,
            "formEncType",
            n.formEncType,
            n,
            null
          ), Ze(
            e,
            t,
            "formMethod",
            n.formMethod,
            n,
            null
          ), Ze(
            e,
            t,
            "formTarget",
            n.formTarget,
            n,
            null
          )) : (Ze(e, t, "encType", n.encType, n, null), Ze(e, t, "method", n.method, n, null), Ze(e, t, "target", n.target, n, null)));
        if (a == null || typeof a == "symbol" || typeof a == "boolean") {
          e.removeAttribute(l);
          break;
        }
        a = Lr(a), e.setAttribute(l, a);
        break;
      case "onClick":
        a != null && (e.onclick = vl);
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
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:actuate",
          a
        );
        break;
      case "xlinkArcrole":
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:arcrole",
          a
        );
        break;
      case "xlinkRole":
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:role",
          a
        );
        break;
      case "xlinkShow":
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:show",
          a
        );
        break;
      case "xlinkTitle":
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:title",
          a
        );
        break;
      case "xlinkType":
        Dl(
          e,
          "http://www.w3.org/1999/xlink",
          "xlink:type",
          a
        );
        break;
      case "xmlBase":
        Dl(
          e,
          "http://www.w3.org/XML/1998/namespace",
          "xml:base",
          a
        );
        break;
      case "xmlLang":
        Dl(
          e,
          "http://www.w3.org/XML/1998/namespace",
          "xml:lang",
          a
        );
        break;
      case "xmlSpace":
        Dl(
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
          l = Ov.get(l) || l, Ur(e, l, a);
        else return;
    }
    Ye = !0;
  }
  function Qu(e, t, l, a, n, i) {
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
        a != null && (e.onclick = vl);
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
        if (!Af.hasOwnProperty(l))
          e: {
            if (l[0] === "o" && l[1] === "n" && (n = l.endsWith("Capture"), i = l.slice(2, n ? l.length - 7 : void 0), t = e[At] || null, t = t != null ? t[l] : null, typeof t == "function" && e.removeEventListener(i, t, n), typeof a == "function")) {
              typeof t != "function" && t !== null && (l in e ? e[l] = null : e.hasAttribute(l) && e.removeAttribute(l)), e.addEventListener(i, a, n);
              break e;
            }
            Ye = !0, l in e ? e[l] = a : a === !0 ? e.setAttribute(l, "") : Ur(e, l, a);
          }
        return;
    }
    Ye = !0;
  }
  function Et(e, t, l) {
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
            var f = l[i];
            if (f != null)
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
                  Ze(e, t, i, f, l, null);
              }
          }
        n && Ze(e, t, "srcSet", l.srcSet, l, null), a && Ze(e, t, "src", l.src, l, null);
        return;
      case "input":
        Ue("invalid", e);
        var x = i = f = n = null, z = null, q = null;
        for (a in l)
          if (l.hasOwnProperty(a)) {
            var Q = l[a];
            if (Q != null)
              switch (a) {
                case "name":
                  n = Q;
                  break;
                case "type":
                  f = Q;
                  break;
                case "checked":
                  z = Q;
                  break;
                case "defaultChecked":
                  q = Q;
                  break;
                case "value":
                  i = Q;
                  break;
                case "defaultValue":
                  x = Q;
                  break;
                case "children":
                case "dangerouslySetInnerHTML":
                  if (Q != null)
                    throw Error(c(137, t));
                  break;
                default:
                  Ze(e, t, a, Q, l, null);
              }
          }
        Hf(
          e,
          i,
          x,
          z,
          q,
          f,
          n,
          !1
        );
        return;
      case "select":
        Ue("invalid", e), a = f = i = null;
        for (n in l)
          if (l.hasOwnProperty(n) && (x = l[n], x != null))
            switch (n) {
              case "value":
                i = x;
                break;
              case "defaultValue":
                f = x;
                break;
              case "multiple":
                a = x;
              default:
                Ze(e, t, n, x, l, null);
            }
        t = i, l = f, e.multiple = !!a, t != null ? fn(e, !!a, t, !1) : l != null && fn(e, !!a, l, !0);
        return;
      case "textarea":
        Ue("invalid", e), i = n = a = null;
        for (f in l)
          if (l.hasOwnProperty(f) && (x = l[f], x != null))
            switch (f) {
              case "value":
                a = x;
                break;
              case "defaultValue":
                n = x;
                break;
              case "children":
                i = x;
                break;
              case "dangerouslySetInnerHTML":
                if (x != null) throw Error(c(91));
                break;
              default:
                Ze(e, t, f, x, l, null);
            }
        kf(e, a, n, i);
        return;
      case "option":
        for (z in l)
          l.hasOwnProperty(z) && (a = l[z], a != null) && (z === "selected" ? e.selected = a && typeof a != "function" && typeof a != "symbol" : Ze(e, t, z, a, l, null));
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
        for (a = 0; a < Ki.length; a++)
          Ue(Ki[a], e);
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
        for (q in l)
          if (l.hasOwnProperty(q) && (a = l[q], a != null))
            switch (q) {
              case "children":
              case "dangerouslySetInnerHTML":
                throw Error(c(137, t));
              default:
                Ze(e, t, q, a, l, null);
            }
        return;
      default:
        if (Ks(t)) {
          for (Q in l)
            l.hasOwnProperty(Q) && (a = l[Q], a !== void 0 && Qu(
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
    for (x in l)
      l.hasOwnProperty(x) && (a = l[x], a != null && Ze(e, t, x, a, l, null));
  }
  var px = {};
  function mx(e, t, l, a) {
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
        var n = null, i = null, f = null, x = null, z = null, q = null, Q = null;
        for ($ in l) {
          var ae = l[$];
          if (l.hasOwnProperty($) && ae != null)
            switch ($) {
              case "checked":
                break;
              case "value":
                break;
              case "defaultValue":
                z = ae;
              default:
                a.hasOwnProperty($) || Ze(e, t, $, null, a, ae);
            }
        }
        for (var L in a) {
          var $ = a[L];
          if (ae = l[L], a.hasOwnProperty(L) && ($ != null || ae != null))
            switch (L) {
              case "type":
                $ !== ae && (Ye = !0), i = $;
                break;
              case "name":
                $ !== ae && (Ye = !0), n = $;
                break;
              case "checked":
                $ !== ae && (Ye = !0), q = $;
                break;
              case "defaultChecked":
                $ !== ae && (Ye = !0), Q = $;
                break;
              case "value":
                $ !== ae && (Ye = !0), f = $;
                break;
              case "defaultValue":
                $ !== ae && (Ye = !0), x = $;
                break;
              case "children":
              case "dangerouslySetInnerHTML":
                if ($ != null)
                  throw Error(c(137, t));
                break;
              default:
                $ !== ae && Ze(
                  e,
                  t,
                  L,
                  $,
                  a,
                  ae
                );
            }
        }
        Qs(
          e,
          f,
          x,
          z,
          q,
          Q,
          i,
          n
        );
        return;
      case "select":
        $ = f = x = L = null;
        for (i in l)
          if (z = l[i], l.hasOwnProperty(i) && z != null)
            switch (i) {
              case "value":
                break;
              case "multiple":
                $ = z;
              default:
                a.hasOwnProperty(i) || Ze(
                  e,
                  t,
                  i,
                  null,
                  a,
                  z
                );
            }
        for (n in a)
          if (i = a[n], z = l[n], a.hasOwnProperty(n) && (i != null || z != null))
            switch (n) {
              case "value":
                i !== z && (Ye = !0), L = i;
                break;
              case "defaultValue":
                i !== z && (Ye = !0), x = i;
                break;
              case "multiple":
                i !== z && (Ye = !0), f = i;
              default:
                i !== z && Ze(
                  e,
                  t,
                  n,
                  i,
                  a,
                  z
                );
            }
        t = x, l = f, a = $, L != null ? fn(e, !!l, L, !1) : !!a != !!l && (t != null ? fn(e, !!l, t, !0) : fn(e, !!l, l ? [] : "", !1));
        return;
      case "textarea":
        $ = L = null;
        for (x in l)
          if (n = l[x], l.hasOwnProperty(x) && n != null && !a.hasOwnProperty(x))
            switch (x) {
              case "value":
                break;
              case "children":
                break;
              default:
                Ze(e, t, x, null, a, n);
            }
        for (f in a)
          if (n = a[f], i = l[f], a.hasOwnProperty(f) && (n != null || i != null))
            switch (f) {
              case "value":
                n !== i && (Ye = !0), L = n;
                break;
              case "defaultValue":
                n !== i && (Ye = !0), $ = n;
                break;
              case "children":
                break;
              case "dangerouslySetInnerHTML":
                if (n != null) throw Error(c(91));
                break;
              default:
                n !== i && Ze(e, t, f, n, a, i);
            }
        Lf(e, L, $);
        return;
      case "option":
        for (var fe in l)
          L = l[fe], l.hasOwnProperty(fe) && L != null && !a.hasOwnProperty(fe) && (fe === "selected" ? e.selected = !1 : Ze(
            e,
            t,
            fe,
            null,
            a,
            L
          ));
        for (z in a)
          L = a[z], $ = l[z], a.hasOwnProperty(z) && L !== $ && (L != null || $ != null) && (z === "selected" ? (L !== $ && (Ye = !0), e.selected = L && typeof L != "function" && typeof L != "symbol") : Ze(
            e,
            t,
            z,
            L,
            a,
            $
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
          L = l[ve], l.hasOwnProperty(ve) && L != null && !a.hasOwnProperty(ve) && Ze(e, t, ve, null, a, L);
        for (q in a)
          if (L = a[q], $ = l[q], a.hasOwnProperty(q) && L !== $ && (L != null || $ != null))
            switch (q) {
              case "children":
              case "dangerouslySetInnerHTML":
                if (L != null)
                  throw Error(c(137, t));
                break;
              default:
                Ze(
                  e,
                  t,
                  q,
                  L,
                  a,
                  $
                );
            }
        return;
      default:
        if (Ks(t)) {
          for (var Ae in l)
            L = l[Ae], l.hasOwnProperty(Ae) && L !== void 0 && !a.hasOwnProperty(Ae) && Qu(
              e,
              t,
              Ae,
              void 0,
              a,
              L
            );
          for (Q in a)
            L = a[Q], $ = l[Q], !a.hasOwnProperty(Q) || L === $ || L === void 0 && $ === void 0 || Qu(
              e,
              t,
              Q,
              L,
              a,
              $
            );
          return;
        }
    }
    for (var B in l)
      L = l[B], l.hasOwnProperty(B) && L != null && !a.hasOwnProperty(B) && Ze(e, t, B, null, a, L);
    for (ae in a)
      L = a[ae], $ = l[ae], !a.hasOwnProperty(ae) || L === $ || L == null && $ == null || Ze(e, t, ae, L, a, $);
  }
  function Qp(e) {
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
  function vx() {
    if (typeof performance.getEntriesByType == "function") {
      for (var e = 0, t = 0, l = performance.getEntriesByType("resource"), a = 0; a < l.length; a++) {
        var n = l[a], i = n.transferSize, f = n.initiatorType, x = n.duration;
        if (i && x && Qp(f)) {
          for (f = 0, x = n.responseEnd, a += 1; a < l.length; a++) {
            var z = l[a], q = z.startTime;
            if (q > x) break;
            var Q = z.transferSize, ae = z.initiatorType;
            Q && Qp(ae) && (z = z.responseEnd, f += Q * (z < x ? 1 : (x - q) / (z - q)));
          }
          if (--a, t += 8 * (i + f) / (n.duration / 1e3), e++, 10 < e) break;
        }
      }
      if (0 < e) return t / e / 1e6;
    }
    return navigator.connection && (e = navigator.connection.downlink, typeof e == "number") ? e : 5;
  }
  var Zu = null, Ku = null;
  function Fi(e) {
    return e.nodeType === 9 ? e : e.ownerDocument;
  }
  function Zp(e) {
    switch (e) {
      case "http://www.w3.org/2000/svg":
        return 1;
      case "http://www.w3.org/1998/Math/MathML":
        return 2;
      default:
        return 0;
    }
  }
  function Kp(e, t) {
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
  function Jp(e, t, l, a) {
    return l = Fi(
      l
    ).createElement(e), l[bt] = a, l[At] = t, Et(l, e, t), gt(l), l;
  }
  function Ju(e, t) {
    return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.children == "bigint" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
  }
  var Fu = null;
  function bx() {
    var e = window.event;
    return e && e.type === "popstate" ? e === Fu ? !1 : (Fu = e, !0) : (Fu = null, !1);
  }
  var Wu = typeof setTimeout == "function" ? setTimeout : void 0, xx = typeof clearTimeout == "function" ? clearTimeout : void 0, Fp = typeof Promise == "function" ? Promise : void 0, Wp = typeof requestAnimationFrame == "function" ? requestAnimationFrame : Wu, yx = typeof queueMicrotask == "function" ? queueMicrotask : typeof Fp < "u" ? function(e) {
    return Fp.resolve(null).then(e).catch(wx);
  } : Wu;
  function wx(e) {
    setTimeout(function() {
      throw e;
    });
  }
  function va(e) {
    return e === "head";
  }
  function Ip(e, t) {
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
          id(
            e.ownerDocument.documentElement
          );
        else if (l === "head") {
          l = e.ownerDocument.head, id(l);
          for (var i = l.firstChild; i; ) {
            var f = i.nextSibling, x = i.nodeName;
            i[hi] || x === "SCRIPT" || x === "STYLE" || x === "LINK" && i.rel.toLowerCase() === "stylesheet" || l.removeChild(i), i = f;
          }
        } else
          l === "body" && id(e.ownerDocument.body);
      l = n;
    } while (l);
    Fn(t);
  }
  function Pp(e, t) {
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
  function e0(e, t, l) {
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
  function t0(e, t) {
    e = e.style, t = t.style;
    var l = t != null ? t.hasOwnProperty("viewTransitionName") ? t.viewTransitionName : t.hasOwnProperty("view-transition-name") ? t["view-transition-name"] : null : null;
    e.viewTransitionName = l == null || typeof l == "boolean" ? "" : ("" + l).trim(), l = t != null ? t.hasOwnProperty("viewTransitionClass") ? t.viewTransitionClass : t.hasOwnProperty("view-transition-class") ? t["view-transition-class"] : null : null, e.viewTransitionClass = l == null || typeof l == "boolean" ? "" : ("" + l).trim(), e.display === "inline-block" && (t == null ? e.display = e.margin = "" : (l = t.display, e.display = l == null || typeof l == "boolean" ? "" : l, l = t.margin, l != null ? e.margin = l : (l = t.hasOwnProperty("marginTop") ? t.marginTop : t["margin-top"], e.marginTop = l == null || typeof l == "boolean" ? "" : l, t = t.hasOwnProperty("marginBottom") ? t.marginBottom : t["margin-bottom"], e.marginBottom = t == null || typeof t == "boolean" ? "" : t)));
  }
  function Sx(e, t, l) {
    return l = l.ownerDocument.defaultView, {
      rect: e,
      abs: t.position === "absolute" || t.position === "fixed",
      clip: t.clipPath !== "none" || t.overflow !== "visible" || t.filter !== "none" || t.mask !== "none" || t.mask !== "none" || t.borderRadius !== "0px",
      view: 0 <= e.bottom && 0 <= e.right && e.top <= l.innerHeight && e.left <= l.innerWidth
    };
  }
  function Iu(e) {
    var t = e.getBoundingClientRect(), l = getComputedStyle(e);
    return Sx(t, l, e);
  }
  function Ex(e) {
    return e.documentElement.clientHeight;
  }
  function Tx(e) {
    this.addEventListener("load", e), this.addEventListener("error", e);
  }
  function _x(e, t, l, a, n, i, f, x, z) {
    var q = t.nodeType === 9 ? t : t.ownerDocument;
    try {
      var Q = q.startViewTransition({
        update: function() {
          var L = q.defaultView, $ = L.navigation && L.navigation.transition, fe = q.fonts.status;
          a();
          var ve = [];
          if (fe === "loaded" && (Ex(q), q.fonts.status === "loading" && ve.push(q.fonts.ready)), fe = ve.length, e !== null)
            for (var Ae = e.suspenseyImages, B = 0, U = 0; U < Ae.length; U++) {
              var X = Ae[U];
              if (!X.complete) {
                var te = X.getBoundingClientRect();
                if (0 < te.bottom && 0 < te.right && te.top < L.innerHeight && te.left < L.innerWidth) {
                  if (B += S0(X), B > Zo) {
                    ve.length = fe;
                    break;
                  }
                  X = new Promise(
                    Tx.bind(X)
                  ), ve.push(X);
                }
              }
            }
          if (0 < ve.length)
            return L = Promise.race([
              Promise.all(ve),
              new Promise(function(pe) {
                return setTimeout(pe, 500);
              })
            ]).then(n, n), ($ ? Promise.allSettled([$.finished, L]) : L).then(i, i);
          if (n(), $)
            return $.finished.then(
              i,
              i
            );
          i();
        },
        types: l
      });
      q.__reactViewTransition = Q;
      var ae = [];
      return Q.ready.then(
        function() {
          for (var L = q.documentElement.getAnimations({
            subtree: !0
          }), $ = 0; $ < L.length; $++) {
            var fe = L[$], ve = fe.effect, Ae = ve.pseudoElement;
            if (Ae != null && Ae.startsWith("::view-transition")) {
              ae.push(fe), fe = ve.getKeyframes();
              for (var B = Ae = void 0, U = !0, X = 0; X < fe.length; X++) {
                var te = fe[X], pe = te.width;
                if (Ae === void 0) Ae = pe;
                else if (Ae !== pe) {
                  U = !1;
                  break;
                }
                if (pe = te.height, B === void 0) B = pe;
                else if (B !== pe) {
                  U = !1;
                  break;
                }
                delete te.width, delete te.height, te.transform === "none" && delete te.transform;
              }
              U && Ae !== void 0 && B !== void 0 && (ve.setKeyframes(fe), U = getComputedStyle(
                ve.target,
                ve.pseudoElement
              ), U.width !== Ae || U.height !== B) && (U = fe[0], U.width = Ae, U.height = B, U = fe[fe.length - 1], U.width = Ae, U.height = B, ve.setKeyframes(fe));
            }
          }
          f();
        },
        function(L) {
          q.__reactViewTransition === Q && (q.__reactViewTransition = null);
          try {
            typeof L == "object" && L !== null && L.name === "InvalidStateError" && (L.message === "View transition was skipped because document visibility state is hidden." || L.message === "Skipping view transition because document visibility state has become hidden." || L.message === "Skipping view transition because viewport size changed." || L.message === "Transition was aborted because of invalid state") && (L = null), L !== null && z(L);
          } finally {
            a(), n(), f();
          }
        }
      ), Q.finished.finally(function() {
        for (var L = 0; L < ae.length; L++)
          ae[L].cancel();
        q.__reactViewTransition === Q && (q.__reactViewTransition = null), x();
      }), Q;
    } catch {
      return a(), n(), f(), null;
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
  function l0(e) {
    return {
      name: e,
      group: new Wa("group", e),
      imagePair: new Wa("image-pair", e),
      old: new Wa("old", e),
      new: new Wa("new", e)
    };
  }
  function Jt(e) {
    this._fragmentFiber = e, this._observers = this._eventListeners = null;
  }
  Jt.prototype.addEventListener = function(e, t, l) {
    var a = null, n = null;
    if (!(l != null && typeof l != "boolean" && (a = l.signal || null, a !== null && a.aborted))) {
      this._eventListeners === null && (this._eventListeners = []);
      var i = this._eventListeners;
      if (n0(i, e, t, l) === -1) {
        var f = this, x = t;
        l != null && typeof l != "boolean" && l.once === !0 && (x = function(z) {
          f.removeEventListener(
            e,
            t,
            l
          ), typeof t == "function" ? t.call(this, z) : t.handleEvent(z);
        }), a !== null && (n = f.removeEventListener.bind(
          f,
          e,
          t,
          l
        ), a.addEventListener("abort", n, { once: !0 }), n = a.removeEventListener.bind(a, "abort", n)), a = $n(l), i.push({
          type: e,
          listener: t,
          optionsOrUseCapture: l,
          attachedListener: x,
          cleanup: n
        }), p(
          this._fragmentFiber.child,
          !1,
          Mx,
          e,
          x,
          a
        );
      }
      this._eventListeners = i;
    }
  };
  function Mx(e, t, l, a) {
    return N(e).addEventListener(
      t,
      l,
      a
    ), !1;
  }
  Jt.prototype.removeEventListener = function(e, t, l) {
    var a = this._eventListeners;
    if (a !== null && (t = n0(
      a,
      e,
      t,
      l
    ), t !== -1)) {
      var n = a[t];
      l = n.attachedListener;
      var i = n.cleanup;
      n = $n(n.optionsOrUseCapture), p(
        this._fragmentFiber.child,
        !1,
        zx,
        e,
        l,
        n
      ), a.splice(t, 1), i !== null && i();
    }
  };
  function zx(e, t, l, a) {
    return N(e).removeEventListener(
      t,
      l,
      a
    ), !1;
  }
  function $n(e) {
    return e != null && typeof e != "boolean" && (e.once === !0 || e.signal instanceof AbortSignal) ? { capture: e.capture, passive: e.passive } : e;
  }
  function a0(e) {
    return e == null ? "c=0" : typeof e == "boolean" ? "c=" + (e ? "1" : "0") : "c=" + (e.capture ? "1" : "0");
  }
  function n0(e, t, l, a) {
    if (e.length === 0) return -1;
    a = a0(a);
    for (var n = 0; n < e.length; n++) {
      var i = e[n];
      if (i.type === t && i.listener === l && a0(i.optionsOrUseCapture) === a)
        return n;
    }
    return -1;
  }
  Jt.prototype.dispatchEvent = function(e) {
    var t = w(
      this._fragmentFiber
    );
    if (t === null) return !0;
    t = N(t);
    var l = this._eventListeners;
    if (l !== null && 0 < l.length || !e.bubbles) {
      var a = t.nodeType === 9 ? t.createComment("") : document.createTextNode("");
      if (l)
        for (var n = 0; n < l.length; n++) {
          var i = l[n];
          a.addEventListener(
            i.type,
            i.attachedListener,
            $n(i.optionsOrUseCapture)
          );
        }
      if (t.appendChild(a), e = a.dispatchEvent(e), l)
        for (n = 0; n < l.length; n++)
          i = l[n], a.removeEventListener(
            i.type,
            i.attachedListener,
            $n(i.optionsOrUseCapture)
          );
      return t.removeChild(a), e;
    }
    return t.dispatchEvent(e);
  }, Jt.prototype.focus = function(e) {
    p(
      this._fragmentFiber.child,
      !0,
      i0,
      e,
      void 0,
      void 0
    );
  };
  function i0(e, t) {
    return e.tag === 6 ? !1 : (e = N(e), Bx(e, t));
  }
  Jt.prototype.focusLast = function(e) {
    var t = [];
    p(
      this._fragmentFiber.child,
      !0,
      Pu,
      t,
      void 0,
      void 0
    );
    for (var l = t.length - 1; 0 <= l && !i0(t[l], e); l--) ;
  };
  function Pu(e, t) {
    return t.push(e), !1;
  }
  Jt.prototype.blur = function() {
    var e = w(
      this._fragmentFiber
    );
    e !== null && (e = N(e), e = Fi(e).activeElement, e !== null && p(
      this._fragmentFiber.child,
      !1,
      Nx,
      e,
      void 0,
      void 0
    ));
  };
  function Nx(e, t) {
    return e.tag === 6 ? !1 : (e = N(e), e === t || e.contains(t) ? (t.blur(), !0) : !1);
  }
  Jt.prototype.observeUsing = function(e) {
    this._observers === null && (this._observers = /* @__PURE__ */ new Set()), this._observers.add(e), p(
      this._fragmentFiber.child,
      !1,
      jx,
      e,
      void 0,
      void 0
    );
  };
  function jx(e, t) {
    return e.tag === 6 || (e = N(e), t.observe(e)), !1;
  }
  Jt.prototype.unobserveUsing = function(e) {
    var t = this._observers;
    if (t !== null && t.has(e)) {
      t.delete(e), p(
        this._fragmentFiber.child,
        !1,
        Ax,
        e,
        void 0,
        void 0
      );
      for (var l = t = 0; l < hl.length; l++) {
        var a = hl[l];
        a.fragmentInstance === this && a.observer === e ? e.unobserve(a.instance) : hl[t++] = a;
      }
      hl.length = t;
    }
  };
  function Ax(e, t) {
    return e.tag === 6 || (e = N(e), t.unobserve(e)), !1;
  }
  var hl = [], ed = !1;
  function Cx(e, t, l) {
    hl.push({
      fragmentInstance: e,
      observer: t,
      instance: l
    }), ed || (ed = !0, qx(function() {
      ed = !1;
      var a = hl;
      hl = [];
      for (var n = 0; n < a.length; n++) {
        var i = a[n];
        i.observer.unobserve(i.instance);
      }
    }));
  }
  Jt.prototype.getClientRects = function() {
    var e = [];
    return p(
      this._fragmentFiber.child,
      !1,
      Rx,
      e,
      void 0,
      void 0
    ), e;
  };
  function Rx(e, t) {
    if (e.tag === 6) {
      e = e.stateNode;
      var l = e.ownerDocument.createRange();
      l.selectNodeContents(e), t.push.apply(t, l.getClientRects());
    } else
      e = N(e), t.push.apply(t, e.getClientRects());
    return !1;
  }
  Jt.prototype.getRootNode = function(e) {
    var t = w(
      this._fragmentFiber
    );
    return t === null ? this : N(t).getRootNode(e);
  }, Jt.prototype.compareDocumentPosition = function(e) {
    var t = w(
      this._fragmentFiber
    );
    if (t === null) return Node.DOCUMENT_POSITION_DISCONNECTED;
    var l = [];
    p(
      this._fragmentFiber.child,
      !1,
      Pu,
      l,
      void 0,
      void 0
    );
    var a = N(t);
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
      return l === e ? n = Node.DOCUMENT_POSITION_CONTAINS : a & Node.DOCUMENT_POSITION_CONTAINED_BY && (l = E(t)[1], l === null ? n = Node.DOCUMENT_POSITION_PRECEDING : (e = N(l).compareDocumentPosition(
        e
      ), n = e === 0 || e & Node.DOCUMENT_POSITION_FOLLOWING ? Node.DOCUMENT_POSITION_FOLLOWING : Node.DOCUMENT_POSITION_PRECEDING)), n |= Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC;
    }
    t = N(l[0]), n = N(l[l.length - 1]);
    var i = S(this._fragmentFiber) ? t.parentElement : a;
    if (i == null)
      return Node.DOCUMENT_POSITION_DISCONNECTED;
    a = i.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_CONTAINED_BY, i = i.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_CONTAINED_BY;
    var f = t.compareDocumentPosition(e), x = n.compareDocumentPosition(e), z = f & Node.DOCUMENT_POSITION_CONTAINED_BY || x & Node.DOCUMENT_POSITION_CONTAINED_BY;
    return x = a && i && f & Node.DOCUMENT_POSITION_FOLLOWING && x & Node.DOCUMENT_POSITION_PRECEDING, t = a && t === e || i && n === e || z || x ? Node.DOCUMENT_POSITION_CONTAINED_BY : !a && t === e || !i && n === e ? Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC : f, t & Node.DOCUMENT_POSITION_DISCONNECTED || t & Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC || Ox(
      t,
      this._fragmentFiber,
      l[0],
      l[l.length - 1],
      e
    ) ? t : Node.DOCUMENT_POSITION_IMPLEMENTATION_SPECIFIC;
  };
  function Ox(e, t, l, a, n) {
    var i = Aa(n);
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
        for (i = t, t = w(t); i !== null; ) {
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
    return e & Node.DOCUMENT_POSITION_PRECEDING ? ((t = !!i) && !(t = i === l) && (t = A(
      l,
      i,
      H
    ), t === null ? t = !1 : (p(
      t,
      !0,
      G,
      i,
      l
    ), i = D, D = null, t = i !== null)), t) : e & Node.DOCUMENT_POSITION_FOLLOWING ? ((t = !!i) && !(t = i === a) && (t = A(
      a,
      i,
      H
    ), t === null ? t = !1 : (p(
      t,
      !0,
      R,
      i,
      a
    ), i = D, k = D = null, t = i !== null)), t) : !1;
  }
  function r0(e, t) {
    var l = e.ownerDocument.createRange();
    l.selectNodeContents(e), e = l.getBoundingClientRect(), window.scrollTo(
      window.scrollX + e.left,
      t ? window.scrollY + e.top : window.scrollY + e.bottom - window.innerHeight
    );
  }
  Jt.prototype.scrollIntoView = function(e) {
    if (typeof e == "object") throw Error(c(566));
    var t = [];
    p(
      this._fragmentFiber.child,
      !1,
      Pu,
      t,
      void 0,
      void 0
    );
    var l = e !== !1;
    if (t.length === 0) {
      var a = E(
        this._fragmentFiber
      );
      if (a = l ? a[1] || a[0] || w(this._fragmentFiber) : a[0] || a[1], a === null) return;
      if (a.tag === 6) {
        e = N(a), r0(e, l);
        return;
      }
      if (a = N(a), a.nodeType !== 9) {
        if (a.nodeType === 11) {
          l = "host" in a ? a.host : null, l !== null && l.scrollIntoView(e);
          return;
        }
        a.scrollIntoView(e);
      }
    }
    for (a = l ? t.length - 1 : 0; a !== (l ? -1 : t.length); ) {
      var n = t[a];
      n.tag === 6 ? (n = N(n), r0(n, l)) : N(n).scrollIntoView(e), a += l ? -1 : 1;
    }
  };
  function Dx(e, t) {
    return e = N(e), o0(e, t), !1;
  }
  function o0(e, t) {
    e.reactFragments == null && (e.reactFragments = /* @__PURE__ */ new Set()), e.reactFragments.add(t);
  }
  function s0(e, t) {
    var l = t._eventListeners;
    if (l !== null)
      for (var a = 0; a < l.length; a++) {
        var n = l[a];
        e.addEventListener(
          n.type,
          n.attachedListener,
          $n(n.optionsOrUseCapture)
        );
      }
    e.nodeType !== 3 && (l = t._observers, l !== null && l.forEach(function(i) {
      for (var f = 0, x = 0; x < hl.length; x++) {
        var z = hl[x];
        (z.fragmentInstance !== t || z.observer !== i || z.instance !== e) && (hl[f++] = z);
      }
      hl.length = f, i.observe(e);
    }), o0(e, t));
  }
  function Ux(e, t) {
    var l = t._eventListeners;
    if (l !== null)
      for (var a = 0; a < l.length; a++) {
        var n = l[a];
        e.removeEventListener(
          n.type,
          n.attachedListener,
          $n(n.optionsOrUseCapture)
        );
      }
    e.nodeType !== 3 && (l = t._observers, l !== null && l.forEach(function(i) {
      typeof i.rootMargin == "string" ? Cx(
        t,
        i,
        e
      ) : i.unobserve(e);
    }), e.reactFragments != null && e.reactFragments.delete(t));
  }
  function td(e) {
    var t = e.firstChild;
    for (t && t.nodeType === 10 && (t = t.nextSibling); t; ) {
      var l = t;
      switch (t = t.nextSibling, l.nodeName) {
        case "HTML":
        case "HEAD":
        case "BODY":
          td(l), Dr(l);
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
  function Hx(e, t, l, a) {
    for (; e.nodeType === 1; ) {
      var n = l;
      if (e.nodeName.toLowerCase() !== t.toLowerCase()) {
        if (!a && (e.nodeName !== "INPUT" || e.type !== "hidden"))
          break;
      } else if (a) {
        if (!e[hi])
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
      if (e = rl(e.nextSibling), e === null) break;
    }
    return null;
  }
  function Lx(e, t, l) {
    if (t === "") return null;
    for (; e.nodeType !== 3; )
      if ((e.nodeType !== 1 || e.nodeName !== "INPUT" || e.type !== "hidden") && !l || (e = rl(e.nextSibling), e === null)) return null;
    return e;
  }
  function c0(e, t) {
    for (; e.nodeType !== 8; )
      if ((e.nodeType !== 1 || e.nodeName !== "INPUT" || e.type !== "hidden") && !t || (e = rl(e.nextSibling), e === null)) return null;
    return e;
  }
  function ld(e) {
    return e.data === "$?" || e.data === "$~";
  }
  function ad(e) {
    return e.data === "$!" || e.data === "$?" && e.ownerDocument.readyState !== "loading";
  }
  function kx(e, t) {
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
  function rl(e) {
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
  var nd = null;
  function u0(e) {
    e = e.nextSibling;
    for (var t = 0; e; ) {
      if (e.nodeType === 8) {
        var l = e.data;
        if (l === "/$" || l === "/&") {
          if (t === 0)
            return rl(e.nextSibling);
          t--;
        } else
          l !== "$" && l !== "$!" && l !== "$?" && l !== "$~" && l !== "&" || t++;
      }
      e = e.nextSibling;
    }
    return null;
  }
  function d0(e) {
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
  function Bx(e, t) {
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
  function qx(e) {
    Wp(function() {
      Wp(function(t) {
        return e(t);
      });
    });
  }
  function f0(e, t, l) {
    switch (t = Fi(l), e) {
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
  function g0(e, t, l) {
    for (var a in l) {
      var n = l[a];
      l.hasOwnProperty(a) && n != null && Ze(e, t, a, null, px, n);
    }
    l.dangerouslySetInnerHTML != null && (e.textContent = ""), e.onclick === vl && (e.onclick = null), Dr(e);
  }
  function id(e) {
    for (var t = e.attributes; t.length; )
      e.removeAttributeNode(t[0]);
    Dr(e);
  }
  var ol = /* @__PURE__ */ new Map(), h0 = /* @__PURE__ */ new Set();
  function Wi(e) {
    if (typeof e.getRootNode == "function") {
      var t = e.getRootNode();
      if (t.nodeType === 9 || t.nodeType === 11) return t;
    }
    return e.nodeType === 9 ? e : e.ownerDocument;
  }
  var Zl = ce.d;
  ce.d = {
    f: Gx,
    r: Yx,
    D: Xx,
    C: $x,
    L: Vx,
    m: Qx,
    X: Kx,
    S: Zx,
    M: Jx
  };
  function Gx() {
    var e = Zl.f(), t = ko();
    return e || t;
  }
  function Yx(e) {
    var t = cn(e);
    t !== null && t.tag === 5 && t.type === "form" ? mh(t) : Zl.r(e);
  }
  var Vn = typeof document > "u" ? null : document;
  function p0(e, t, l) {
    var a = Vn;
    if (a && typeof t == "string" && t) {
      var n = Pt(t);
      n = 'link[rel="' + e + '"][href="' + n + '"]', typeof l == "string" && (n += '[crossorigin="' + l + '"]'), h0.has(n) || (h0.add(n), e = { rel: e, crossOrigin: l, href: t }, a.querySelector(n) === null && (t = a.createElement("link"), Et(t, "link", e), gt(t), a.head.appendChild(t)));
    }
  }
  function Xx(e) {
    Zl.D(e), p0("dns-prefetch", e, null);
  }
  function $x(e, t) {
    Zl.C(e, t), p0("preconnect", e, t);
  }
  function Vx(e, t, l) {
    Zl.L(e, t, l);
    var a = Vn;
    if (a && e && t) {
      var n = 'link[rel="preload"][as="' + Pt(t) + '"]';
      t === "image" && l && l.imageSrcSet ? (n += '[imagesrcset="' + Pt(
        l.imageSrcSet
      ) + '"]', typeof l.imageSizes == "string" && (n += '[imagesizes="' + Pt(
        l.imageSizes
      ) + '"]')) : n += '[href="' + Pt(e) + '"]';
      var i = n;
      switch (t) {
        case "style":
          i = Qn(e);
          break;
        case "script":
          i = Zn(e);
      }
      if (!(ol.has(i) || (e = _(
        {
          rel: "preload",
          href: t === "image" && l && l.imageSrcSet ? void 0 : e,
          as: t
        },
        l
      ), ol.set(i, e), a.querySelector(n) !== null || t === "style" && a.querySelector(Ii(i)) || t === "script" && a.querySelector(Pi(i))))) {
        var f = a.createElement("link");
        Et(f, "link", e), t === "style" && (f[Or] = !0, f.onload = f.onerror = function() {
          Nf(f);
        }), gt(f), a.head.appendChild(f);
      }
    }
  }
  function Qx(e, t) {
    Zl.m(e, t);
    var l = Vn;
    if (l && e) {
      var a = t && typeof t.as == "string" ? t.as : "script", n = 'link[rel="modulepreload"][as="' + Pt(a) + '"][href="' + Pt(e) + '"]', i = n;
      switch (a) {
        case "audioworklet":
        case "paintworklet":
        case "serviceworker":
        case "sharedworker":
        case "worker":
        case "script":
          i = Zn(e);
      }
      if (!ol.has(i) && (e = _({ rel: "modulepreload", href: e }, t), ol.set(i, e), l.querySelector(n) === null)) {
        switch (a) {
          case "audioworklet":
          case "paintworklet":
          case "serviceworker":
          case "sharedworker":
          case "worker":
          case "script":
            if (l.querySelector(Pi(i)))
              return;
        }
        a = l.createElement("link"), Et(a, "link", e), gt(a), l.head.appendChild(a);
      }
    }
  }
  function Zx(e, t, l) {
    Zl.S(e, t, l);
    var a = Vn;
    if (a && e) {
      var n = un(a).hoistableStyles, i = Qn(e);
      t = t || "default";
      var f = n.get(i);
      if (!f) {
        var x = { loading: 0, preload: null };
        if (f = a.querySelector(
          Ii(i)
        ))
          x.loading = 5;
        else {
          e = _(
            { rel: "stylesheet", href: e, "data-precedence": t },
            l
          ), (l = ol.get(i)) && rd(e, l);
          var z = f = a.createElement("link");
          gt(z), Et(z, "link", e), z._p = new Promise(function(q, Q) {
            z.onload = q, z.onerror = Q;
          }), z.addEventListener("load", function() {
            x.loading |= 1;
          }), z.addEventListener("error", function() {
            x.loading |= 2;
          }), x.loading |= 4, Vo(f, t, a);
        }
        f = {
          type: "stylesheet",
          instance: f,
          count: 1,
          state: x
        }, n.set(i, f);
      }
    }
  }
  function Kx(e, t) {
    Zl.X(e, t);
    var l = Vn;
    if (l && e) {
      var a = un(l).hoistableScripts, n = Zn(e), i = a.get(n);
      i || (i = l.querySelector(Pi(n)), i || (e = _({ src: e, async: !0 }, t), (t = ol.get(n)) && od(e, t), i = l.createElement("script"), gt(i), Et(i, "link", e), l.head.appendChild(i)), i = {
        type: "script",
        instance: i,
        count: 1,
        state: null
      }, a.set(n, i));
    }
  }
  function Jx(e, t) {
    Zl.M(e, t);
    var l = Vn;
    if (l && e) {
      var a = un(l).hoistableScripts, n = Zn(e), i = a.get(n);
      i || (i = l.querySelector(Pi(n)), i || (e = _({ src: e, async: !0, type: "module" }, t), (t = ol.get(n)) && od(e, t), i = l.createElement("script"), gt(i), Et(i, "link", e), l.head.appendChild(i)), i = {
        type: "script",
        instance: i,
        count: 1,
        state: null
      }, a.set(n, i));
    }
  }
  function m0(e, t, l, a) {
    var n = (n = ze.current) ? Wi(n) : null;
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
          ).hoistableStyles, f = i.get(e);
          if (f || (n = n.ownerDocument || n, f = {
            type: "stylesheet",
            instance: null,
            count: 0,
            state: { loading: 0, preload: null }
          }, i.set(e, f), (i = n.querySelector(
            Ii(e)
          )) ? i._p || (f.instance = i, f.state.loading = 5) : (i = ol.get(e), i || (i = {
            rel: "preload",
            as: "style",
            href: l.href,
            crossOrigin: l.crossOrigin,
            integrity: l.integrity,
            media: l.media,
            hrefLang: l.hrefLang,
            referrerPolicy: l.referrerPolicy
          }, ol.set(e, i)), Fx(
            n,
            e,
            i,
            f.state
          ))), t && a === null)
            throw Error(c(528, ""));
          return f;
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
    return 'href="' + Pt(e) + '"';
  }
  function Ii(e) {
    return 'link[rel="stylesheet"][' + e + "]";
  }
  function v0(e) {
    return _({}, e, {
      "data-precedence": e.precedence,
      precedence: null
    });
  }
  function Fx(e, t, l, a) {
    if (t = e.querySelector(
      'link[rel="preload"][as="style"][' + t + "]"
    )) {
      if (t[Or] !== !0) {
        a.loading = 1;
        return;
      }
    } else
      t = e.createElement("link"), t[Or] = !0, t.onload = t.onerror = Nf.bind(null, t), Et(t, "link", l), gt(t), e.head.appendChild(t);
    a.preload = t, t.addEventListener("load", function() {
      return a.loading |= 1;
    }), t.addEventListener("error", function() {
      return a.loading |= 2;
    });
  }
  function Zn(e) {
    return '[src="' + Pt(e) + '"]';
  }
  function Pi(e) {
    return "script[async]" + e;
  }
  function b0(e, t, l) {
    if (t.count++, t.instance === null)
      switch (t.type) {
        case "style":
          var a = e.querySelector(
            'style[data-href~="' + Pt(l.href) + '"]'
          );
          if (a)
            return t.instance = a, gt(a), a;
          var n = _({}, l, {
            "data-href": l.href,
            "data-precedence": l.precedence,
            href: null,
            precedence: null
          });
          return a = (e.ownerDocument || e).createElement(
            "style"
          ), gt(a), Et(a, "style", n), Vo(a, l.precedence, e), t.instance = a;
        case "stylesheet":
          n = Qn(l.href);
          var i = e.querySelector(
            Ii(n)
          );
          if (i)
            return t.state.loading |= 4, t.instance = i, gt(i), i;
          a = v0(l), (n = ol.get(n)) && rd(a, n), i = (e.ownerDocument || e).createElement("link"), gt(i);
          var f = i;
          return f._p = new Promise(function(x, z) {
            f.onload = x, f.onerror = z;
          }), Et(i, "link", a), t.state.loading |= 4, Vo(i, l.precedence, e), t.instance = i;
        case "script":
          return i = Zn(l.src), (n = e.querySelector(
            Pi(i)
          )) ? (t.instance = n, gt(n), n) : (a = l, (n = ol.get(i)) && (a = _({}, l), od(a, n)), e = e.ownerDocument || e, n = e.createElement("script"), gt(n), Et(n, "link", a), e.head.appendChild(n), t.instance = n);
        case "void":
          return null;
        default:
          throw Error(c(443, t.type));
      }
    else
      t.type === "stylesheet" && (t.state.loading & 4) === 0 && (a = t.instance, t.state.loading |= 4, Vo(a, l.precedence, e));
    return t.instance;
  }
  function Vo(e, t, l) {
    for (var a = l.querySelectorAll(
      'link[rel="stylesheet"][data-precedence],style[data-precedence]'
    ), n = a.length ? a[a.length - 1] : null, i = n, f = 0; f < a.length; f++) {
      var x = a[f];
      if (x.dataset.precedence === t) i = x;
      else if (i !== n) break;
    }
    i ? i.parentNode.insertBefore(e, i.nextSibling) : (t = l.nodeType === 9 ? l.head : l, t.insertBefore(e, t.firstChild));
  }
  function rd(e, t) {
    e.crossOrigin == null && (e.crossOrigin = t.crossOrigin), e.referrerPolicy == null && (e.referrerPolicy = t.referrerPolicy), e.title == null && (e.title = t.title);
  }
  function od(e, t) {
    e.crossOrigin == null && (e.crossOrigin = t.crossOrigin), e.referrerPolicy == null && (e.referrerPolicy = t.referrerPolicy), e.integrity == null && (e.integrity = t.integrity);
  }
  var Qo = null;
  function x0(e, t, l) {
    if (Qo === null) {
      var a = /* @__PURE__ */ new Map(), n = Qo = /* @__PURE__ */ new Map();
      n.set(l, a);
    } else
      n = Qo, a = n.get(l), a || (a = /* @__PURE__ */ new Map(), n.set(l, a));
    if (a.has(e)) return a;
    for (a.set(e, null), l = l.getElementsByTagName(e), n = 0; n < l.length; n++) {
      var i = l[n];
      if (!(i[hi] || i[bt] || e === "link" && i.getAttribute("rel") === "stylesheet") && i.namespaceURI !== "http://www.w3.org/2000/svg") {
        var f = i.getAttribute(t) || "";
        f = e + f;
        var x = a.get(f);
        x ? x.push(i) : a.set(f, [i]);
      }
    }
    return a;
  }
  function sd(e, t, l) {
    e = e.ownerDocument || e, e.head.insertBefore(
      l,
      t === "title" ? e.querySelector("head > title") : null
    );
  }
  function Wx(e, t, l) {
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
  function y0(e, t) {
    return e === "img" && t.src != null && t.src !== "" && t.onLoad == null && t.loading !== "lazy";
  }
  function w0(e) {
    return !(e.type === "stylesheet" && (e.state.loading & 3) === 0);
  }
  function S0(e) {
    return (e.width || 100) * (e.height || 100) * (typeof devicePixelRatio == "number" ? devicePixelRatio : 1) * 0.25;
  }
  function E0(e, t) {
    typeof t.decode == "function" && (e.imgCount++, t.complete || (e.imgBytes += S0(t), e.suspenseyImages.push(t)), e = ey.bind(e), t.decode().then(e, e));
  }
  function Ix(e, t, l, a) {
    if (l.type === "stylesheet" && (typeof a.media != "string" || matchMedia(a.media).matches !== !1) && (l.state.loading & 4) === 0) {
      if (l.instance === null) {
        var n = Qn(a.href), i = t.querySelector(
          Ii(n)
        );
        if (i) {
          t = i._p, t !== null && typeof t == "object" && typeof t.then == "function" && (e.count++, e = er.bind(e), t.then(e, e)), l.state.loading |= 4, l.instance = i, gt(i);
          return;
        }
        i = t.ownerDocument || t, a = v0(a), (n = ol.get(n)) && rd(a, n), i = i.createElement("link"), gt(i);
        var f = i;
        f._p = new Promise(function(x, z) {
          f.onload = x, f.onerror = z;
        }), Et(i, "link", a), l.instance = i;
      }
      e.stylesheets === null && (e.stylesheets = /* @__PURE__ */ new Map()), e.stylesheets.set(l, t), (t = l.state.preload) && (l.state.loading & 3) === 0 && (e.count++, l = er.bind(e), t.addEventListener("load", l), t.addEventListener("error", l));
    }
  }
  var Zo = 0;
  function Px(e, t) {
    return e.stylesheets && e.count === 0 && Jo(e, e.stylesheets), 0 < e.count || 0 < e.imgCount ? function(l) {
      var a = setTimeout(function() {
        if (e.stylesheets && Jo(e, e.stylesheets), e.unsuspend) {
          var i = e.unsuspend;
          e.unsuspend = null, i();
        }
      }, 6e4 + t);
      0 < e.imgBytes && Zo === 0 && (Zo = 62500 * vx());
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
  function T0(e) {
    if (e.count === 0 && (e.imgCount === 0 || !e.waitingForImages)) {
      if (e.stylesheets) Jo(e, e.stylesheets);
      else if (e.unsuspend) {
        var t = e.unsuspend;
        e.unsuspend = null, t();
      }
    }
  }
  function er() {
    this.count--, T0(this);
  }
  function ey() {
    this.imgCount--, T0(this);
  }
  var Ko = null;
  function Jo(e, t) {
    e.stylesheets = null, e.unsuspend !== null && (e.count++, Ko = /* @__PURE__ */ new Map(), t.forEach(ty, e), Ko = null, er.call(e));
  }
  function ty(e, t) {
    if (!(t.state.loading & 4)) {
      var l = Ko.get(e);
      if (l) var a = l.get(null);
      else {
        l = /* @__PURE__ */ new Map(), Ko.set(e, l);
        for (var n = e.querySelectorAll(
          "link[data-precedence],style[data-precedence]"
        ), i = 0; i < n.length; i++) {
          var f = n[i];
          (f.nodeName === "LINK" || f.getAttribute("media") !== "not all") && (l.set(f.dataset.precedence, f), a = f);
        }
        a && l.set(null, a);
      }
      n = t.instance, f = n.getAttribute("data-precedence"), i = l.get(f) || a, i === a && l.set(null, n), l.set(f, n), this.count++, a = er.bind(this), n.addEventListener("load", a), n.addEventListener("error", a), i ? i.parentNode.insertBefore(n, i.nextSibling) : (e = e.nodeType === 9 ? e.head : e, e.insertBefore(n, e.firstChild)), t.state.loading |= 4;
    }
  }
  var Kn = {
    $$typeof: le,
    Provider: null,
    Consumer: null,
    _currentValue: Se,
    _currentValue2: Se,
    _threadCount: 0
  };
  function ly(e, t, l, a, n, i, f, x, z) {
    this.tag = 1, this.containerInfo = e, this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.next = this.pendingContext = this.context = this.cancelPendingCommit = null, this.callbackPriority = 0, this.expirationTimes = Ys(-1), this.entangledLanes = this.shellSuspendCounter = this.errorRecoveryDisabledLanes = this.expiredLanes = this.warmLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Ys(0), this.hiddenUpdates = Ys(null), this.identifierPrefix = a, this.onUncaughtError = n, this.onCaughtError = i, this.onRecoverableError = f, this.pooledCache = null, this.pooledCacheLanes = 0, this.formState = z, this.transitionTypes = null, this.incompleteTransitions = /* @__PURE__ */ new Map();
  }
  function _0(e, t, l, a, n, i, f, x, z, q, Q, ae) {
    return e = new ly(
      e,
      t,
      l,
      f,
      z,
      q,
      Q,
      ae,
      x
    ), t = 1, i === !0 && (t |= 24), i = Ct(3, null, null, t), e.current = i, i.stateNode = e, t = Ec(), t.refCount++, e.pooledCache = t, t.refCount++, i.memoizedState = {
      element: a,
      isDehydrated: l,
      cache: t
    }, zc(i), e;
  }
  function M0(e) {
    return e ? (e = yn, e) : yn;
  }
  function z0(e, t, l, a, n, i) {
    n = M0(n), a.context === null ? a.context = n : a.pendingContext = n, a = ia(t), a.payload = { element: l }, i = i === void 0 ? null : i, i !== null && (a.callback = i), l = ra(e, a, t), l !== null && (Ut(l, e, t), Ci(l, e, t));
  }
  function N0(e, t) {
    if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
      var l = e.retryLane;
      e.retryLane = l !== 0 && l < t ? l : t;
    }
  }
  function cd(e, t) {
    N0(e, t), (e = e.alternate) && N0(e, t);
  }
  function j0(e) {
    if (e.tag === 13 || e.tag === 31) {
      var t = Da(e, 67108864);
      t !== null && Ut(t, e, 67108864), cd(e, 67108864);
    }
  }
  function A0(e) {
    if (e.tag === 13 || e.tag === 31) {
      var t = Kt();
      t = Xs(t);
      var l = Da(e, t);
      l !== null && Ut(l, e, t), cd(e, t);
    }
  }
  var Jn = !0;
  function ay(e, t, l, a) {
    var n = P.T;
    P.T = null;
    var i = ce.p;
    try {
      ce.p = 2, ud(e, t, l, a);
    } finally {
      ce.p = i, P.T = n;
    }
  }
  function ny(e, t, l, a) {
    var n = P.T;
    P.T = null;
    var i = ce.p;
    try {
      ce.p = 8, ud(e, t, l, a);
    } finally {
      ce.p = i, P.T = n;
    }
  }
  function ud(e, t, l, a) {
    if (Jn) {
      var n = dd(a);
      if (n === null)
        Vu(
          e,
          t,
          a,
          Fo,
          l
        ), R0(e, a);
      else if (ry(
        n,
        e,
        t,
        l,
        a
      ))
        a.stopPropagation();
      else if (R0(e, a), t & 4 && -1 < iy.indexOf(e)) {
        for (; n !== null; ) {
          var i = cn(n);
          if (i !== null)
            switch (i.tag) {
              case 3:
                if (i = i.stateNode, i.current.memoizedState.isDehydrated) {
                  var f = ja(i.pendingLanes);
                  if (f !== 0) {
                    var x = i;
                    for (x.pendingLanes |= 2, x.entangledLanes |= 2; f; ) {
                      var z = 1 << 31 - Gt(f);
                      x.entanglements[1] |= z, f &= ~z;
                    }
                    zl(i), (Xe & 6) === 0 && (Uo = Bt() + 500, Zi(0));
                  }
                }
                break;
              case 31:
              case 13:
                x = Da(i, 2), x !== null && Ut(x, i, 2), ko(), cd(i, 2);
            }
          if (i = dd(a), i === null && Vu(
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
        Vu(
          e,
          t,
          a,
          null,
          l
        );
    }
  }
  function dd(e) {
    return e = Fs(e), fd(e);
  }
  var Fo = null;
  function fd(e) {
    if (Fo = null, e = Aa(e), e !== null) {
      var t = g(e);
      if (t === null) e = null;
      else {
        var l = t.tag;
        if (l === 13) {
          if (e = h(t), e !== null) return e;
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
  function C0(e) {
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
        switch (vv()) {
          case mf:
            return 2;
          case vf:
            return 8;
          case Nr:
          case bv:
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
  var gd = !1, ba = null, xa = null, ya = null, tr = /* @__PURE__ */ new Map(), lr = /* @__PURE__ */ new Map(), wa = [], iy = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset".split(
    " "
  );
  function R0(e, t) {
    switch (e) {
      case "focusin":
      case "focusout":
        ba = null;
        break;
      case "dragenter":
      case "dragleave":
        xa = null;
        break;
      case "mouseover":
      case "mouseout":
        ya = null;
        break;
      case "pointerover":
      case "pointerout":
        tr.delete(t.pointerId);
        break;
      case "gotpointercapture":
      case "lostpointercapture":
        lr.delete(t.pointerId);
    }
  }
  function ar(e, t, l, a, n, i) {
    return e === null || e.nativeEvent !== i ? (e = {
      blockedOn: t,
      domEventName: l,
      eventSystemFlags: a,
      nativeEvent: i,
      targetContainers: [n]
    }, t !== null && (t = cn(t), t !== null && j0(t)), e) : (e.eventSystemFlags |= a, t = e.targetContainers, n !== null && t.indexOf(n) === -1 && t.push(n), e);
  }
  function ry(e, t, l, a, n) {
    switch (t) {
      case "focusin":
        return ba = ar(
          ba,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "dragenter":
        return xa = ar(
          xa,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "mouseover":
        return ya = ar(
          ya,
          e,
          t,
          l,
          a,
          n
        ), !0;
      case "pointerover":
        var i = n.pointerId;
        return tr.set(
          i,
          ar(
            tr.get(i) || null,
            e,
            t,
            l,
            a,
            n
          )
        ), !0;
      case "gotpointercapture":
        return i = n.pointerId, lr.set(
          i,
          ar(
            lr.get(i) || null,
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
  function O0(e) {
    var t = Aa(e.target);
    if (t !== null) {
      var l = g(t);
      if (l !== null) {
        if (t = l.tag, t === 13) {
          if (t = h(l), t !== null) {
            e.blockedOn = t, _f(e.priority, function() {
              A0(l);
            });
            return;
          }
        } else if (t === 31) {
          if (t = v(l), t !== null) {
            e.blockedOn = t, _f(e.priority, function() {
              A0(l);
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
      var l = dd(e.nativeEvent);
      if (l === null) {
        l = e.nativeEvent;
        var a = new l.constructor(
          l.type,
          l
        );
        Js = a, l.target.dispatchEvent(a), Js = null;
      } else
        return t = cn(l), t !== null && j0(t), e.blockedOn = l, !1;
      t.shift();
    }
    return !0;
  }
  function D0(e, t, l) {
    Wo(e) && l.delete(t);
  }
  function oy() {
    gd = !1, ba !== null && Wo(ba) && (ba = null), xa !== null && Wo(xa) && (xa = null), ya !== null && Wo(ya) && (ya = null), tr.forEach(D0), lr.forEach(D0);
  }
  function Io(e, t) {
    e.blockedOn === t && (e.blockedOn = null, gd || (gd = !0, r.unstable_scheduleCallback(
      r.unstable_NormalPriority,
      oy
    )));
  }
  var Po = null;
  function U0(e) {
    Po !== e && (Po = e, r.unstable_scheduleCallback(
      r.unstable_NormalPriority,
      function() {
        Po === e && (Po = null);
        for (var t = 0; t < e.length; t += 3) {
          var l = e[t], a = e[t + 1], n = e[t + 2];
          if (typeof a != "function") {
            if (fd(a || l) === null)
              continue;
            break;
          }
          var i = cn(l);
          i !== null && (e.splice(t, 3), t -= 3, Kc(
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
    function t(z) {
      return Io(z, e);
    }
    ba !== null && Io(ba, e), xa !== null && Io(xa, e), ya !== null && Io(ya, e), tr.forEach(t), lr.forEach(t);
    for (var l = 0; l < wa.length; l++) {
      var a = wa[l];
      a.blockedOn === e && (a.blockedOn = null);
    }
    for (; 0 < wa.length && (l = wa[0], l.blockedOn === null); )
      O0(l), l.blockedOn === null && wa.shift();
    if (l = (e.ownerDocument || e).$$reactFormReplay, l != null)
      for (a = 0; a < l.length; a += 3) {
        var n = l[a], i = l[a + 1], f = n[At] || null;
        if (typeof i == "function")
          f || U0(l);
        else if (f) {
          var x = null;
          if (i && i.hasAttribute("formAction")) {
            if (n = i, f = i[At] || null)
              x = f.formAction;
            else if (fd(n) !== null) continue;
          } else x = f.action;
          typeof x == "function" ? l[a + 1] = x : (l.splice(a, 3), a -= 3), U0(l);
        }
      }
  }
  function H0() {
    function e(i) {
      i.canIntercept && i.info === "react-transition" && i.intercept({
        handler: function() {
          return new Promise(function(f) {
            return n = f;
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
  function hd(e) {
    this._internalRoot = e;
  }
  es.prototype.render = hd.prototype.render = function(e) {
    var t = this._internalRoot;
    if (t === null) throw Error(c(409));
    var l = t.current, a = Kt();
    z0(l, a, e, t, null, null);
  }, es.prototype.unmount = hd.prototype.unmount = function() {
    var e = this._internalRoot;
    if (e !== null) {
      this._internalRoot = null;
      var t = e.containerInfo;
      z0(e.current, 2, null, e, null, null), ko(), t[sn] = null;
    }
  };
  function es(e) {
    this._internalRoot = e;
  }
  es.prototype.unstable_scheduleHydration = function(e) {
    if (e) {
      var t = Tf();
      e = { blockedOn: null, target: e, priority: t };
      for (var l = 0; l < wa.length && t !== 0 && t < wa[l].priority; l++) ;
      wa.splice(l, 0, e), l === 0 && O0(e);
    }
  };
  var L0 = s.version;
  if (L0 !== "19.3.1")
    throw Error(
      c(
        527,
        L0,
        "19.3.1"
      )
    );
  ce.findDOMNode = function(e) {
    var t = e._reactInternals;
    if (t === void 0)
      throw typeof e.render == "function" ? Error(c(188)) : (e = Object.keys(e).join(","), Error(c(268, e)));
    return e = b(t), e = e !== null ? y(e) : null, e = e === null ? null : e.stateNode, e;
  };
  var sy = {
    bundleType: 0,
    version: "19.3.1",
    rendererPackageName: "react-dom",
    currentDispatcherRef: P,
    reconcilerVersion: "19.3.1"
  };
  if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
    var ts = __REACT_DEVTOOLS_GLOBAL_HOOK__;
    if (!ts.isDisabled && ts.supportsFiber)
      try {
        di = ts.inject(
          sy
        ), qt = ts;
      } catch {
      }
  }
  return ir.createRoot = function(e, t) {
    if (!u(e)) throw Error(c(299));
    var l = !1, a = "", n = Mh, i = zh, f = Nh;
    return t != null && (t.unstable_strictMode === !0 && (l = !0), t.identifierPrefix !== void 0 && (a = t.identifierPrefix), t.onUncaughtError !== void 0 && (n = t.onUncaughtError), t.onCaughtError !== void 0 && (i = t.onCaughtError), t.onRecoverableError !== void 0 && (f = t.onRecoverableError)), t = _0(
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
      f,
      H0
    ), e[sn] = t.current, $u(e), new hd(t);
  }, ir.hydrateRoot = function(e, t, l) {
    if (!u(e)) throw Error(c(299));
    var a = !1, n = "", i = Mh, f = zh, x = Nh, z = null;
    return l != null && (l.unstable_strictMode === !0 && (a = !0), l.identifierPrefix !== void 0 && (n = l.identifierPrefix), l.onUncaughtError !== void 0 && (i = l.onUncaughtError), l.onCaughtError !== void 0 && (f = l.onCaughtError), l.onRecoverableError !== void 0 && (x = l.onRecoverableError), l.formState !== void 0 && (z = l.formState)), t = _0(
      e,
      1,
      !0,
      t,
      l ?? null,
      a,
      n,
      z,
      i,
      f,
      x,
      H0
    ), t.context = M0(null), l = t.current, a = Kt(), a = Xs(a), n = ia(a), n.callback = null, ra(l, n, a), l = a, t.current.lanes = l, gi(t, l), zl(t), e[sn] = t.current, $u(e), new es(t);
  }, ir.version = "19.3.1", ir;
}
var K0;
function xy() {
  if (K0) return vd.exports;
  K0 = 1;
  function r() {
    if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(r);
      } catch (s) {
        console.error(s);
      }
  }
  return r(), vd.exports = by(), vd.exports;
}
var yy = xy();
const wy = "#lg-console-root{position:fixed;inset:0;z-index:9000;font-family:-apple-system,BlinkMacSystemFont,SF Pro Text,Segoe UI,system-ui,sans-serif;color:var(--lg-foreground);background:#050810}#lg-console-root *,#lg-console-root *:before,#lg-console-root *:after{box-sizing:border-box}.lg-app{--lg-fill: #22d6b8;--lg-on: #22d6b8;--lg-off: rgb(255 255 255 / .16);--lg-destructive: #ff5d5d;--lg-corner-shape: squircle;position:fixed;inset:0;display:flex;flex-direction:column;overflow:hidden;background:#050810}.lg-aurora{position:fixed;inset:0;width:100%;height:100%;display:block;pointer-events:none}.lg-stage{position:relative;z-index:1;display:flex;flex-direction:column;height:100%;overflow:hidden}.lg-toolbar-wrap{padding:14px 16px 0}.lg-capsulebar{display:flex;align-items:center;gap:10px;padding:10px 18px 0;flex-wrap:wrap}.lg-spacer{flex:1 1 auto}.lg-capsule{display:flex;align-items:center;gap:4px 14px;flex-wrap:wrap;padding:9px 16px;font-size:12px;line-height:1}.lg-cap-item{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}.lg-cap-divider{width:1px;height:13px;background:#ffffff29;margin-inline-end:7px}.lg-dot{width:7px;height:7px;border-radius:50%;background:#ffffff73;box-shadow:0 0 8px #ffffff40;flex:none}.lg-dot.ok{background:#35e6a6;box-shadow:0 0 9px #35e6a6bf}.lg-dot.warn{background:#ffc65c;box-shadow:0 0 9px #ffc65cb3}.lg-dot.bad{background:#ff6b6b;box-shadow:0 0 9px #ff6b6bb3}.lg-body{flex:1 1 auto;overflow:auto;padding:16px 18px 32px;scrollbar-width:thin}.lg-view{max-width:1280px;margin:0 auto;display:flex;flex-direction:column;gap:16px}.lg-view-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:4px 4px 0}.lg-view-head h1{margin:0;font-size:22px;font-weight:650;letter-spacing:.01em}.lg-view-sub{margin:6px 0 0;font-size:12.5px;max-width:78ch;color:#ffffff9e;line-height:1.5}.lg-head-actions{display:flex;align-items:center;gap:12px}.lg-grid{display:grid;gap:16px}.lg-grid.bots{grid-template-columns:repeat(auto-fill,minmax(320px,1fr))}.lg-grid.two{grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}.lg-grid.orch{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}.lg-col{display:flex;flex-direction:column;gap:16px;min-width:0}@media(max-width:1040px){.lg-grid.orch{grid-template-columns:minmax(0,1fr)}}.lg-card{padding:18px;display:flex;flex-direction:column;gap:12px;min-width:0;color:var(--lg-foreground)}.lg-card-head{display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px}.lg-card-head h2{margin:0;font-size:15px;font-weight:600;letter-spacing:.01em}.lg-card-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end;flex-shrink:0}.lg-card-actions button,.lg-toolbar-wrap button{white-space:nowrap}.lg-card-foot{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding-top:2px}.lg-sub{margin-top:4px;font-size:12px;color:#ffffff94;line-height:1.45}.lg-chips{display:flex;flex-wrap:wrap;gap:7px;align-items:center}.lg-chip{display:inline-flex;align-items:center;gap:5px;max-width:100%;padding:3px 9px;border-radius:999px;border:1px solid rgb(255 255 255 / .12);background:#ffffff0f;color:#ffffffdb;font-size:11.5px;line-height:1.5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lg-chip.ok{color:#8ff2cd;border-color:#40e6b05c;background:#20b48429}.lg-chip.warn{color:#ffd489;border-color:#ffc65c57;background:#be821e29}.lg-chip.bad{color:#faa;border-color:#ff6b6b5c;background:#be3c3c2e}.lg-chip.info{color:#a9c6ff;border-color:#789eff57;background:#506edc29}.lg-kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:12px;margin:0}.lg-kv div{display:flex;flex-direction:column;gap:3px;min-width:0}.lg-kv dt{font-size:10px;text-transform:uppercase;letter-spacing:.09em;color:#ffffff7a}.lg-kv dd{margin:0;font-size:13.5px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;direction:ltr;unicode-bidi:isolate}.lg-list{display:flex;flex-direction:column}.lg-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 0;border-top:1px solid rgb(255 255 255 / .07)}.lg-row:first-child{border-top:0}.lg-row-main{display:flex;flex-direction:column;gap:5px;min-width:0}.lg-row-title{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:13px}.lg-row-controls{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}.lg-toggle{display:inline-flex;align-items:center;gap:7px;font-size:11.5px;color:#ffffffb8;white-space:nowrap}.lg-arrow{color:#ffffff73}.lg-form{display:flex;align-items:flex-end;gap:10px;flex-wrap:wrap}.lg-form>.lg-grow{flex:1 1 180px;min-width:150px}.lg-field-label{font-size:10.5px;text-transform:uppercase;letter-spacing:.08em;color:#ffffff80;margin-bottom:5px}.lg-stack{display:flex;flex-direction:column;gap:10px}.lg-note,.lg-empty,.lg-footnote{font-size:12px;color:#ffffff8f;line-height:1.5;margin:0}.lg-empty{font-size:13px;padding:10px 0}.lg-error{font-size:12px;color:#ff9d9d;margin:0;overflow-wrap:anywhere}.lg-warn{font-size:12px;color:#ffd489;margin:0;line-height:1.5}.lg-mono{font-family:ui-monospace,SFMono-Regular,SF Mono,Menlo,Consolas,monospace;font-size:11.5px;letter-spacing:-.01em;direction:ltr;unicode-bidi:isolate}.lg-pre{margin:4px 0;padding:10px 12px;border:1px solid rgb(255 255 255 / .12);border-radius:10px;background:#00000040;font-size:11.5px;line-height:1.55;white-space:pre-wrap;word-break:break-all;overflow-x:auto}.lg-link{background:none;border:0;padding:0;color:#8fd8ff;cursor:pointer;font:inherit}.lg-link:hover{text-decoration:underline}.lg-live{display:inline-flex;align-items:center;gap:8px;font-size:12px;color:#ffffffb8}.lg-scrollbox{max-height:280px;overflow:auto;scrollbar-width:thin;padding-inline-end:4px}.lg-scrollbox.tall{max-height:460px}.lg-feed-row{display:grid;grid-template-columns:132px 132px minmax(0,1fr);gap:4px 12px;padding:7px 0;border-top:1px solid rgb(255 255 255 / .06);font-size:12px;align-items:baseline}.lg-feed-row:first-child{border-top:0}.lg-feed-time{color:#ffffff80;white-space:nowrap}.lg-feed-action{color:#9fe7ff;font-weight:550;overflow-wrap:anywhere}.lg-feed-row .lg-note,.lg-feed-row .lg-mono{overflow-wrap:anywhere}.lg-json{margin:0;max-height:420px;overflow:auto;padding:12px;border-radius:14px;background:#00000059;border:1px solid rgb(255 255 255 / .08);font-family:ui-monospace,SFMono-Regular,SF Mono,Menlo,Consolas,monospace;font-size:11.5px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere}.lg-toast{position:fixed;left:50%;bottom:26px;transform:translate(-50%);max-width:min(560px,86vw);padding:10px 18px;font-size:12.5px;z-index:10000}.lg-toast.bad{color:#ffb3b3}.lg-quickstart{max-width:1280px;margin:0 auto 16px;display:flex;flex-direction:column;gap:16px}.lg-steps{display:flex;gap:10px;flex-wrap:wrap;margin:0;padding:0;list-style:none}.lg-steps li{padding:5px 12px;border-radius:999px;border:1px solid rgb(255 255 255 / .12);color:#ffffff80;font-size:12px}.lg-steps li.active{color:#9fe7ff;border-color:#78c7ff66;background:#3c8cdc29}.lg-steps li.done{color:#8ff2cd;border-color:#40e6b04d}.lg-field{display:flex;flex-direction:column;gap:6px;font-size:12.5px;color:#ffffffb8}.lg-textarea{width:100%;resize:vertical;min-height:74px;padding:10px 12px;border-radius:12px;border:1px solid rgb(255 255 255 / .14);background:#00000047;color:var(--lg-foreground);font:inherit;font-size:13px;line-height:1.5}.lg-textarea:focus-visible{outline:2px solid rgb(120 199 255 / .65);outline-offset:1px}.lg-template-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}.lg-template{display:flex;flex-direction:column;align-items:flex-start;gap:8px;text-align:start;padding:12px 14px;border-radius:16px;border:1px solid rgb(255 255 255 / .12);background:#ffffff0a;color:inherit;font:inherit;cursor:pointer}.lg-template:hover{background:#ffffff14}.lg-template.picked{border-color:#78c7ff80;background:#3c8cdc24}.lg-template .lg-note{margin:0}.lg-connect{display:grid;grid-template-columns:auto minmax(0,1fr);gap:16px;align-items:start}.lg-qr{width:148px;height:148px;border-radius:10px;background:#fff;padding:4px}.lg-connect-body{display:flex;flex-direction:column;gap:10px;min-width:0}.lg-uri{display:block;padding:9px 12px;border-radius:12px;background:#00000059;border:1px solid rgb(255 255 255 / .08);font-size:11.5px;overflow-wrap:anywhere;white-space:pre-wrap;color:#9fe7ff}.lg-chat{display:flex;flex-direction:column;gap:12px}.lg-turn{display:flex;flex-direction:column;gap:6px;max-width:100%}.lg-turn.user{align-items:flex-end}.lg-bubble{max-width:min(640px,92%);padding:9px 13px;border-radius:14px;font-size:13px;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere;background:#ffffff12;border:1px solid rgb(255 255 255 / .1)}.lg-turn.user .lg-bubble{background:#3c8cdc33;border-color:#78c7ff4d}.lg-turn-meta{display:flex;gap:7px;flex-wrap:wrap}.lg-sources{margin:0;padding:8px 12px 8px 26px;border-radius:12px;background:#00000040;border:1px solid rgb(255 255 255 / .06);font-size:12px;color:#ffffffbf;display:flex;flex-direction:column;gap:6px}.lg-sources p{margin:2px 0 0;color:#fff9}.lg-approval{display:flex;flex-direction:column;gap:8px;max-width:520px;padding:12px;border-radius:14px;border:1px solid rgb(255 198 92 / .3);background:#be821e1f}.lg-approval .lg-note{margin:0;color:#ffd489}.lg-chat-input{display:flex;gap:10px;align-items:center}.lg-chat-input>*:first-child{flex:1 1 auto}@media(max-width:720px){.lg-body{padding:12px 12px 28px}.lg-toolbar-wrap{padding:10px 10px 0}.lg-capsulebar{padding:8px 12px 0}.lg-feed-row{grid-template-columns:minmax(0,1fr)}.lg-row{align-items:flex-start;flex-direction:column}.lg-row-controls{justify-content:flex-start}.lg-connect{grid-template-columns:minmax(0,1fr)}.lg-chat-input{flex-direction:column;align-items:stretch}}@media(prefers-reduced-motion:reduce){.lg-app *{scroll-behavior:auto}}";
var Sy = Lm();
const J0 = "glisse-styles";
function Ey(r) {
  if (typeof document > "u" || document.getElementById(J0)) return;
  const s = document.createElement("style");
  s.id = J0, s.textContent = r, document.head.prepend(s);
}
var Ty = `:where(:root,[data-theme=light]){--lg-foreground:#000000e0;--lg-muted:#3c3c4399;--lg-glass:#fff9;--lg-sidebar-glass:#e3e2e199;--lg-glass-active:#ececf0d9;--lg-glass-clear:#ffffff24;--lg-glass-clear-active:#ffffff47;--lg-edge:#00000014;--lg-drop:#0000000f;--lg-selection:#0000001a;--lg-tab-selection:var(--lg-selection);--lg-tab-well:transparent;--lg-tab-vivid:#000 8%;--lg-lens:#00000008;--lg-lens-drop:#0000001c;--lg-segment-track:#7676801f;--lg-segment-thumb:#fff;--lg-segment-label:#000;--lg-segment-lens:#00000008;--lg-surface:#fafafcdb;--lg-surface-edge:#00000014;--lg-shadow:#1919231f;--lg-highlight:#3c3c4317;--lg-hover:#0000000d;--lg-separator:#3c3c4326;--lg-destructive:#ff383c;--lg-track:#3b3b424d;--lg-rail:#0000001a;--lg-within:#0000000f;--lg-within-active:#0000001c;--lg-dialog-action:#0000001a;--lg-dialog-action-active:#0000002b;--lg-on:#34c759;--lg-fill:#08f;--lg-ring:#0006;--lg-lens-shine:-1.5;--lg-rim-shine:.3;--lg-ease:cubic-bezier(.25, .1, .25, 1);--lg-field-glass:#fcfcfc80;--lg-field-glass-active:#ececf0cc;--lg-field-saturate:1.95;--lg-field-gain:1;--lg-field-shine:.5;--lg-field-outline:#0000000f;--lg-field-shade:#00000012;--lg-field-inner:#00000005;--lg-placeholder:#00000080;--lg-input-clear:#00000080;--lg-vibrant:gray;--lg-vibrant-blend:difference;--lg-vibrant-icon:.75}@supports (mix-blend-mode:plus-darker){:where(:root,[data-theme=light]){--lg-vibrant-blend:plus-darker}}:where([data-theme=dark]){--lg-foreground:#fff;--lg-field-glass:#6e6e6e59;--lg-field-glass-active:#96969666;--lg-field-saturate:1.7;--lg-field-gain:1.1;--lg-field-shine:.27;--lg-field-outline:#0003;--lg-field-shade:#0003;--lg-field-inner:transparent;--lg-placeholder:#ffffffa8;--lg-input-clear:#ffffff8c;--lg-vibrant:#7c7c7c;--lg-vibrant-blend:plus-lighter;--lg-vibrant-icon:.65;--lg-muted:#ebebf599;--lg-glass:#2828289e;--lg-sidebar-glass:#1313139e;--lg-glass-active:#4646469e;--lg-glass-clear:#ffffff1f;--lg-glass-clear-active:#ffffff3d;--lg-edge:#ffffff14;--lg-drop:transparent;--lg-selection:#ffffff25;--lg-tab-selection:transparent;--lg-tab-well:#00000040;--lg-tab-vivid:#fff 18%;--lg-lens:#ffffff0e;--lg-lens-drop:transparent;--lg-segment-track:transparent;--lg-segment-thumb:#ebebf54d;--lg-segment-label:#fff;--lg-segment-lens:transparent;--lg-surface:#1c1c1fdb;--lg-surface-edge:#ffffff21;--lg-shadow:#00000061;--lg-highlight:#ebebf521;--lg-hover:#ffffff1a;--lg-separator:#ebebf529;--lg-destructive:#ff4245;--lg-track:#ebebf54d;--lg-rail:#ffffff1a;--lg-within:#ffffff17;--lg-within-active:#ffffff2b;--lg-dialog-action:#ffffff26;--lg-dialog-action-active:#ffffff3d;--lg-on:#30d158;--lg-fill:#0091ff;--lg-ring:#ffffff80;--lg-lens-shine:1;--lg-rim-shine:.13}@media (prefers-color-scheme:dark){:where(:root:not([data-theme=light])){--lg-foreground:#fff;--lg-field-glass:#6e6e6e59;--lg-field-glass-active:#96969666;--lg-field-saturate:1.7;--lg-field-gain:1.1;--lg-field-shine:.27;--lg-field-outline:#0003;--lg-field-shade:#0003;--lg-field-inner:transparent;--lg-placeholder:#ffffffa8;--lg-input-clear:#ffffff8c;--lg-vibrant:#7c7c7c;--lg-vibrant-blend:plus-lighter;--lg-vibrant-icon:.65;--lg-muted:#ebebf599;--lg-glass:#2828289e;--lg-sidebar-glass:#1313139e;--lg-glass-active:#4646469e;--lg-glass-clear:#ffffff1f;--lg-glass-clear-active:#ffffff3d;--lg-edge:#ffffff14;--lg-drop:transparent;--lg-selection:#ffffff25;--lg-tab-selection:transparent;--lg-tab-well:#00000040;--lg-tab-vivid:#fff 18%;--lg-lens:#ffffff0e;--lg-lens-drop:transparent;--lg-segment-track:transparent;--lg-segment-thumb:#ebebf54d;--lg-segment-label:#fff;--lg-segment-lens:transparent;--lg-surface:#1c1c1fdb;--lg-surface-edge:#ffffff21;--lg-shadow:#00000061;--lg-highlight:#ebebf521;--lg-hover:#ffffff1a;--lg-separator:#ebebf529;--lg-destructive:#ff4245;--lg-track:#ebebf54d;--lg-rail:#ffffff1a;--lg-within:#ffffff17;--lg-within-active:#ffffff2b;--lg-dialog-action:#ffffff26;--lg-dialog-action-active:#ffffff3d;--lg-on:#30d158;--lg-fill:#0091ff;--lg-ring:#ffffff80;--lg-lens-shine:1;--lg-rim-shine:.13}}:where([class^=lg-],[class*=\\ lg-],.lg-input-trailing kbd,.lg-radio input,.lg-stepper button,.lg-select select,.lg-spinner>span),:where([class^=lg-],[class*=\\ lg-]):before,:where([class^=lg-],[class*=\\ lg-]):after{corner-shape:var(--lg-corner-shape,round)}.lg-glass{background-color:var(--lg-glass);background-image:var(--lg-rim,none);--lg-finish:brightness(var(--lg-gain,1)) saturate(var(--lg-saturate,1.5));-webkit-backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 1px 3px var(--lg-drop);background-size:100% 100%;position:relative}.lg-glass[data-rim]{box-shadow:0 1px 3px var(--lg-drop)}.lg-glass[data-drawn]{isolation:isolate}.lg-glass[data-drawn=whole]{-webkit-backdrop-filter:none;backdrop-filter:none}.lg-drawn{z-index:-1;border-radius:inherit;pointer-events:none;position:absolute;inset:0;overflow:hidden}.lg-drawn>canvas{width:100%;height:100%;display:block;position:absolute;inset:0}.lg-drawn:after{content:"";background:var(--lg-rim,none) 0 0 / 100% 100%;position:absolute;inset:0}.lg-glass:after{content:"";border-radius:inherit;pointer-events:none;background:radial-gradient(circle 240px at var(--lg-x,50%) var(--lg-y,50%), #ffffff09, #ffffff06 50%, transparent);opacity:0;transition:opacity .22s ease-in-out;position:absolute;inset:0}.lg-glass[data-pressed]:after{opacity:1;transition-duration:0s}.lg-glass[data-variant=regular]{--lg-blur:16px}.lg-glass[data-variant=clear]{--lg-blur:.5px;background-color:var(--lg-glass-clear)}.lg-glass[data-tint]{background-color:color-mix(in srgb, var(--lg-tint) 86%, transparent)}.lg-glass[data-tint][data-variant=clear]{background-color:color-mix(in srgb, var(--lg-tint) 70%, transparent)}.lg-glass[data-interactive]{cursor:default;touch-action:manipulation;-webkit-tap-highlight-color:transparent;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;transition:background-color .2s}.lg-glass[data-interactive]:after{background:radial-gradient(circle 180px at var(--lg-x,50%) var(--lg-y,50%), #fff3, #ffffff12 55%, transparent)}.lg-glass[data-interactive][data-pressed]:not([data-tint]){background-color:var(--lg-glass-active);transition-duration:0s}.lg-glass[data-interactive][data-pressed][data-variant=clear]:not([data-tint]){background-color:var(--lg-glass-clear-active)}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=sm]{--lg-control-size:28px;--lg-control-pad:12px;--lg-control-font:13px}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=md]{--lg-control-size:32px;--lg-control-pad:14px;--lg-control-font:13px}:is(.lg-button,.lg-input,.lg-select,.lg-stepper,.lg-segmented,.lg-dialog)[data-size=lg]{--lg-control-size:40px;--lg-control-pad:16px;--lg-control-font:14px}.lg-button{height:var(--lg-control-size,40px);padding:0 var(--lg-control-pad,16px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);font:inherit;font-size:var(--lg-control-font,14px);cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;--lg-glass:var(--lg-field-glass);--lg-glass-active:var(--lg-field-glass-active);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;border:0;justify-content:center;align-items:center;gap:8px;transition:background-color .2s;display:inline-flex}.lg-button.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-button[data-icon]{padding-left:calc(var(--lg-control-pad,16px) - 4px)}.lg-button[data-icon=only]{width:var(--lg-control-size,40px);padding:0}.lg-button>svg{flex:none;width:20px;height:20px}.lg-button[data-tint]{background-color:var(--lg-glass)}.lg-button:is(:active,[data-pressed]){background-color:var(--lg-glass-active);transition-duration:0s}@media (hover:hover) and (pointer:fine){.lg-button:hover{background-color:var(--lg-glass-active)}}.lg-button:disabled{background-color:var(--lg-glass);opacity:.35;cursor:default}.lg-button[data-destructive]:not([data-tint]){--lg-tint:var(--lg-destructive)}.lg-button:is([data-tint],[data-destructive]){color:var(--lg-tint)}.lg-button[data-variant=filled]{--lg-button-fill:var(--lg-tint,var(--lg-fill));color:#fff}.lg-button[data-destructive]:not([data-variant=filled]){--lg-button-fill:color-mix(in srgb, var(--lg-tint) 86%, transparent);color:#fff}.lg-button:is([data-variant=filled],[data-destructive]),.lg-button:is([data-variant=filled],[data-destructive]):disabled{background-color:var(--lg-button-fill)}.lg-button:is([data-variant=filled],[data-destructive]):is(:active,[data-pressed]){background-color:color-mix(in srgb, var(--lg-button-fill) 85%, #000)}@media (hover:hover) and (pointer:fine){.lg-button:is([data-variant=filled],[data-destructive]):hover{background-color:color-mix(in srgb, var(--lg-button-fill) 88%, #fff)}.lg-button:is([data-variant=filled],[data-destructive]):hover:is(:active,[data-pressed]){background-color:color-mix(in srgb, var(--lg-button-fill) 85%, #000)}}.lg-button[data-morphing]{white-space:nowrap;justify-content:flex-start;overflow:clip}.lg-button-spinner{opacity:var(--lg-spin,1);scale:calc(.5 + .5 * var(--lg-spin,1))}.lg-button-spinner[data-slide]{margin-inline-end:calc((var(--lg-spin,1) - 1) * 20px)}.lg-button.lg-button[data-loading]{cursor:default}.lg-button.lg-button[data-loading]:not([data-variant=filled],[data-destructive]){background-color:var(--lg-glass)}.lg-button.lg-button[data-loading]:is([data-variant=filled],[data-destructive]){background-color:var(--lg-button-fill)}.lg-button:focus-visible,.lg-tab:focus-visible,.lg-switch:focus-visible,.lg-menu-item:focus-visible{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-tab-bar{--lg-tab-width:84px;--lg-tab-height:32px;--lg-tab-inset:4px;--lg-thumb-inset:0px;--lg-lens-grow-x:27px;--lg-lens-grow-y:20px;padding:var(--lg-tab-inset);border-radius:calc(var(--lg-tab-height) / 2 + var(--lg-tab-inset));touch-action:pan-y;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;display:inline-flex;position:relative}.lg-tab-bar-glass{border-radius:inherit;pointer-events:none;position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)>.lg-tab-bar-glass{--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along}:is(.lg-tab-bar,.lg-segmented)>.lg-tab-bar-glass.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-tab-bar-glass:before{content:"";border-radius:inherit;background:radial-gradient(circle 260px at var(--lg-x,20%) 50%, #ffffff17, #ffffff0b 60%, transparent);opacity:0;transition:opacity .16s;position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)[data-lifted] .lg-tab-bar-glass:before{opacity:1;transition-duration:.12s}.lg-tab-labels{--lg-room-x:calc(var(--lg-lens-grow-x) / 2 + 4px);--lg-room-y:calc(var(--lg-lens-grow-y) / 2 + 4px);z-index:1;margin:calc(var(--lg-room-y) * -1) calc(var(--lg-room-x) * -1);padding:var(--lg-room-y) var(--lg-room-x);pointer-events:none;will-change:transform;display:flex;position:relative}.lg-tab-lensed{top:var(--lg-tab-inset);left:var(--lg-tab-inset);color:var(--lg-tab-selected,var(--lg-foreground));visibility:hidden;position:absolute}:is(.lg-tab-bar,.lg-segmented)[data-lensing] .lg-tab-tint{visibility:hidden}.lg-tab,.lg-tab-copy{width:var(--lg-tab-width);height:var(--lg-tab-height);font:inherit;flex:none;justify-content:center;align-items:center;font-size:14px;display:flex}.lg-tab{z-index:1;border-radius:calc(var(--lg-tab-height) / 2);color:var(--lg-muted);cursor:pointer;pointer-events:auto;-webkit-touch-callout:none;background:0 0;border:0;padding:0;text-decoration:none;transition:color .2s;position:relative}.lg-tab:focus-visible{outline-offset:-2px}.lg-tab-face{display:contents}.lg-tab-bar:not([data-away]) .lg-tab[data-selected]>.lg-tab-face{color:#0000}.lg-tab-text{text-box:trim-both cap alphabetic;display:block}.lg-tab-bar[data-icons]{--lg-tab-width:72px;--lg-tab-height:52px;--lg-lens-grow-x:24px;--lg-lens-grow-y:16px;--lg-tab-selected:color-mix(in srgb, var(--lg-fill), var(--lg-tab-vivid))}.lg-tab-bar[data-icons] :is(.lg-tab,.lg-tab-copy){flex-direction:column;gap:1px;font-size:10px;font-weight:500}.lg-tab-bar[data-icons] .lg-tab{color:var(--lg-foreground)}.lg-tab-icon{display:flex}.lg-tab-icon>svg{width:26px;height:26px}@media (hover:hover) and (pointer:fine){.lg-tab:hover{color:var(--lg-foreground)}}.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb{top:calc(var(--lg-tab-inset) + var(--lg-thumb-inset));left:calc(var(--lg-tab-inset) + var(--lg-thumb-inset));width:calc(var(--lg-tab-width) - 2 * var(--lg-thumb-inset));height:calc(var(--lg-tab-height) - 2 * var(--lg-thumb-inset));border-radius:calc(var(--lg-tab-height) / 2 - var(--lg-thumb-inset));pointer-events:none;transform:translateX(calc(var(--lg-tab-width) * var(--lg-index,0)));will-change:transform;transition:opacity .14s;position:absolute}.lg-tab-tint{z-index:1;color:var(--lg-tab-selected,var(--lg-foreground));overflow:hidden}.lg-tab-row{height:var(--lg-tab-height);margin:calc(var(--lg-thumb-inset) * -1) 0 0 calc(var(--lg-thumb-inset) * -1);transform:translateX(calc(var(--lg-tab-width) * var(--lg-index,0) * -1));transform-origin:0 0;will-change:transform;display:flex}.lg-tab-lens.lg-glass{z-index:2;-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:0 calc(7px / var(--lg-lift-y,1)) calc(11px / var(--lg-lift-y,1)) color-mix(in srgb, var(--lg-lens-drop) calc(var(--lg-lift,0) * 100%), transparent);background-color:#0000;background-image:none;transition:opacity .14s,background-color .14s}.lg-tab-bar[data-lifted] .lg-tab-lens.lg-glass{background-color:var(--lg-lens);transition-duration:.1s}.lg-tab-lens:before{content:"";border-radius:inherit;background:var(--lg-selection);transition:opacity .14s;position:absolute;inset:0}.lg-tab-bar .lg-tab-lens:before{background:var(--lg-tab-selection)}.lg-tab-bar .lg-tab-tint{background-color:var(--lg-tab-well);transition:opacity .14s,background-color .14s}.lg-tab-bar[data-lifted] .lg-tab-tint{background-color:#0000;transition-duration:.1s}.lg-tab-bar[data-lensing] .lg-tab-tint{visibility:visible}.lg-tab-bar[data-lensing] .lg-tab-row{visibility:hidden}.lg-tab-bar .lg-tab-lensed{z-index:2}.lg-tab-lens[data-pressed]:after{opacity:.2}.lg-tab-bar[data-lifted] .lg-tab-lens:before{opacity:0;transition-duration:.1s}.lg-tab-rim{border-radius:inherit;opacity:var(--lg-lift,0);position:absolute;inset:0}:is(.lg-tab-bar,.lg-segmented)[data-refracting] .lg-tab-rim{background:var(--lg-rim,none) 0 0 / 100% 100%}:is(.lg-tab-bar,.lg-segmented)[data-refracting][data-light] .lg-tab-rim{background-image:var(--lg-rim-bright,var(--lg-rim,none))}.lg-segmented[data-refracting][data-light] .lg-tab-lens.lg-glass,.lg-tab-bar[data-under][data-light] .lg-tab-lens.lg-glass{z-index:0}.lg-tab-bar[data-under][data-light] .lg-tab-lens.lg-glass,.lg-segmented[data-refracting][data-light] .lg-tab-rim{-webkit-backdrop-filter:var(--lg-filter,none);backdrop-filter:var(--lg-filter,none)}.lg-tab-bar[data-light] .lg-tab-lens:before{opacity:var(--lg-rest,1);transition:none}.lg-tab-bar[data-light] .lg-tab-lens.lg-glass{background-color:color-mix(in srgb, var(--lg-lens) calc(var(--lg-under,0) * 100%), transparent);transition:opacity .14s}:is(.lg-tab-bar,.lg-segmented)[data-hidden] :is(.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb),:is(.lg-tab-bar,.lg-segmented):not([data-ready]):not(:has([data-selected])) :is(.lg-tab-lens,.lg-tab-tint,.lg-segmented-thumb){opacity:0}.lg-segmented{--lg-tab-width:84px;--lg-tab-height:var(--lg-control-size,32px);--lg-tab-inset:0px;--lg-thumb-inset:2px;--lg-lens-grow-x:24px;--lg-lens-grow-y:16px;--lg-tab-selected:var(--lg-segment-label);border-radius:calc(var(--lg-tab-height) / 2);touch-action:pan-y;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;display:inline-flex;position:relative}.lg-segmented>.lg-tab-bar-glass{background-image:var(--lg-rim,none), linear-gradient(var(--lg-segment-track) 0 0)}.lg-segmented :is(.lg-tab,.lg-tab-copy){font-size:13px}.lg-segmented .lg-tab,.lg-segmented .lg-tab:hover{color:var(--lg-segment-label)}.lg-segmented :is(.lg-tab,.lg-tab-copy)[data-selected]{font-weight:500}.lg-segmented .lg-tab-tint{display:none}.lg-segmented-thumb{background:var(--lg-segment-thumb)}.lg-segmented[data-lifted] .lg-segmented-thumb{opacity:0;transition-duration:.1s}.lg-segmented .lg-tab-lens:before{content:none}.lg-segmented[data-lifted] .lg-tab-lens.lg-glass{background-color:var(--lg-segment-lens);transition-duration:.1s}.lg-input{box-sizing:border-box;width:100%;max-width:360px;height:var(--lg-control-size,40px);padding:0 var(--lg-control-pad,14px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;align-items:center;gap:10px;display:flex}.lg-input.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-input input{min-width:0;height:100%;color:inherit;font:inherit;font-size:var(--lg-control-font,14px);background:0 0;border:0;outline:0;flex:1;padding:0}.lg-input input::placeholder{color:var(--lg-placeholder)}.lg-input input::-webkit-search-cancel-button{display:none}.lg-input-icon{width:16px;height:16px;color:var(--lg-placeholder);opacity:var(--lg-vibrant-icon);flex:none;place-items:center;display:grid}.lg-input-icon>svg{width:100%;height:100%}.lg-input[data-drawn] input:placeholder-shown,.lg-input[data-drawn] .lg-input-icon{mix-blend-mode:var(--lg-vibrant-blend)}.lg-input[data-drawn] input:placeholder-shown{caret-color:var(--lg-vibrant)}.lg-input[data-drawn] input::placeholder,.lg-input[data-drawn] .lg-input-icon{color:var(--lg-vibrant)}.lg-input[data-focus-ring]{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-input-trailing{color:var(--lg-placeholder);flex:none;align-items:center;gap:6px;font-size:12px;display:flex}.lg-input-trailing kbd{box-sizing:border-box;min-width:20px;height:20px;color:var(--lg-muted);background:var(--lg-within);box-shadow:inset 0 0 0 .5px color-mix(in srgb, currentColor 30%, transparent);border-radius:6px;place-items:center;padding:0 5px;font:500 12px/1 ui-monospace,SFMono-Regular,Menlo,monospace;display:grid}.lg-input-trailing:has(>kbd:only-child){margin-inline-end:-4px}.lg-input-clear{width:32px;height:min(32px,100%);color:var(--lg-input-clear);cursor:pointer;background:0 0;border:0;border-radius:50%;flex:none;place-items:center;margin-inline-end:-10px;padding:0;display:grid}.lg-input-clear svg{width:14px;height:14px}.lg-input-clear:active{color:var(--lg-foreground)}.lg-input:has(input:disabled){color:var(--lg-placeholder)}.lg-input input:disabled{-webkit-text-fill-color:currentColor;opacity:1}.lg-input:has(input:disabled) .lg-input-icon,.lg-input input:disabled::placeholder{opacity:.5}.lg-switch-thumb,.lg-slider-thumb{--lg-settled:calc(1 - var(--lg-lift,0));--lg-thumb-blur:calc(2px * var(--lg-settled) + var(--lg-thumb-frost,.5px) * var(--lg-lift,0));pointer-events:none;-webkit-backdrop-filter:blur(var(--lg-thumb-blur)) brightness(calc(1 + .15 * var(--lg-settled))) saturate(1.5);backdrop-filter:blur(var(--lg-thumb-blur)) brightness(calc(1 + .15 * var(--lg-settled))) saturate(1.5);border-radius:999px;position:absolute}.lg-ahead-thumb{-webkit-backdrop-filter:blur(2px)brightness(1.15)saturate(1.5);backdrop-filter:blur(2px)brightness(1.15)saturate(1.5)}.lg-switch-thumb,.lg-slider-thumb,.lg-ahead-thumb{box-shadow:0 6px 24px #0003,inset 0 0 0 1.5px #ffffff80,inset 0 2px 1px #ffffff73,inset 2px 7px 24px #00000017,inset -2px -7px 24px #ffffff29}.lg-ahead-thumb{border-radius:999px;width:55px;height:34px;position:absolute;top:40px;left:40px}.lg-thumb-face{border-radius:inherit;background:#fff;position:absolute;inset:0}.lg-switch{--lg-scale:calc(26 / 67);width:calc(160px * var(--lg-scale));height:calc(67px * var(--lg-scale));height:round(calc(67px * var(--lg-scale)), 2px);cursor:pointer;touch-action:pan-y;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:999px;flex:none;padding:0;position:relative}.lg-switch:before{content:"";inset:min(0px, calc((67px * var(--lg-scale) - 44px) / 2)) -8px;position:absolute}.lg-switch-bed{pointer-events:none;position:absolute;inset:-6px -12px}.lg-switch-track,.lg-switch-fill{border-radius:999px;position:absolute}.lg-switch-track{background:var(--lg-off,var(--lg-track));inset:6px 12px}.lg-switch-fill{background:var(--lg-on);opacity:0;inset:0}.lg-switch-inset{visibility:hidden}.lg-switch-inset .lg-switch-track{width:calc((100% - 24px) * (.85 + .1 * var(--lg-lift,0)));height:calc((100% - 12px) * .75 * (.525 + .45 * var(--lg-lift,0)));margin:auto;inset:0}.lg-switch-thumb{top:50%;left:calc(-21.95px * var(--lg-scale));width:calc(146px * var(--lg-scale));height:calc(92px * var(--lg-scale));transform:translateY(-50%)scale(.65)}.lg-switch[aria-checked=true] .lg-switch-fill{opacity:1}.lg-switch[aria-checked=true] .lg-switch-thumb{transform:translate(calc(57.9px * var(--lg-scale)), -50%) scale(.65)}.lg-switch:disabled{opacity:.35;cursor:default}.lg-slider{width:100%;height:40px;position:relative}.lg-slider-bed{pointer-events:none;position:absolute;inset:-4px -16px}.lg-slider-track{background:var(--lg-rail);border-radius:3px;height:6px;position:absolute;inset:21px 16px auto}.lg-slider-fill{width:calc((100% - 36px) * var(--lg-progress) + 18px);border-radius:inherit;background:var(--lg-fill);height:100%;display:block}.lg-slider-magnified{visibility:hidden}.lg-slider-magnified .lg-slider-track{height:calc(var(--lg-slider-line,8px) * (.6 + .4 * var(--lg-lift,0)));border-radius:999px;margin:auto 0;inset:0 16px}.lg-slider-magnified .lg-slider-fill{--lg-travel:calc((100% - 36px) * var(--lg-progress));width:calc(var(--lg-travel) + min(18px, var(--lg-travel) * 4) + max(0px, 18px - (100% - 36px - var(--lg-travel)) * 4))}.lg-slider-thumb{top:0;left:calc((100% - 36px) * var(--lg-progress) - 12px);width:60px;height:40px;scale:.6}.lg-slider input{z-index:1;cursor:pointer;appearance:none;touch-action:pan-y;-webkit-tap-highlight-color:transparent;background:0 0;outline:none;width:100%;height:40px;margin:0;display:block;position:relative}.lg-slider input::-webkit-slider-runnable-track{background:0 0;height:6px}.lg-slider input::-webkit-slider-thumb{width:36px;height:40px;box-shadow:none;opacity:0;touch-action:none;appearance:none;background:0 0;border:0;margin-top:-17px}.lg-slider input::-moz-range-track{background:0 0;height:6px}.lg-slider input::-moz-range-thumb{width:36px;height:40px;box-shadow:none;opacity:0;background:0 0;border:0}.lg-slider:has(input:focus-visible) .lg-slider-thumb{outline:2px solid var(--lg-ring);outline-offset:3px}.lg-slider:has(input:disabled){opacity:.35}.lg-slider input:disabled{cursor:default}.lg-menu{display:inline-flex;position:relative}.lg-menu-card{z-index:10;box-sizing:border-box;width:200px;color:var(--lg-foreground);transform-origin:calc(100% - 20px) 20px;touch-action:none;-webkit-user-select:none;user-select:none;border-radius:20px;font-size:14px;position:absolute;top:0;right:0}.lg-menu-card[data-held=start]{transform-origin:20px 20px;left:0;right:auto}.lg-menu-card[data-side=top]{top:auto;bottom:0}.lg-menu-card[data-phase=leaving]{pointer-events:none}.lg-menu-card[data-phase=ahead]{opacity:.01;pointer-events:none;position:fixed;top:0;left:0}.lg-menu-card[data-phase=ahead] .lg-menu-surface{left:0;right:auto}.lg-menu-surface.lg-glass{--lg-blur:12px;border-radius:inherit;width:100%;height:100%;box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 12px 40px var(--lg-shadow);pointer-events:none;position:absolute;top:0;right:0}.lg-menu-surface.lg-glass[data-rim]{box-shadow:0 12px 40px var(--lg-shadow)}.lg-menu-card[data-held=start] .lg-menu-surface{left:0;right:auto}.lg-menu-card[data-morphing] .lg-menu-surface.lg-glass{--lg-drop-edge:calc(1 - var(--lg-landed,0));box-shadow:inset 0 0 0 .5px color-mix(in srgb, var(--lg-edge) calc(var(--lg-drop-edge) * 100%), transparent), inset 0 1px 1px rgb(255 255 255/calc(.22 * var(--lg-drop-edge))), inset 0 -1px 1px rgb(255 255 255/calc(.08 * var(--lg-drop-edge))), inset 0 0 10px rgb(255 255 255/calc(.12 * var(--lg-drop-edge))), 0 12px 40px var(--lg-shadow);background-image:none}.lg-menu-card[data-morphing] .lg-menu-surface.lg-glass:not([data-drawn]):before{content:"";border-radius:inherit;background:var(--lg-rim,none) 0 0 / 100% 100%;opacity:var(--lg-landed,0);position:absolute;inset:0}.lg-menu-glyph{pointer-events:none;place-items:center;width:40px;height:40px;display:grid;position:absolute;top:0;right:0}.lg-menu-card[data-held=start] .lg-menu-glyph{left:0;right:auto}.lg-menu-glyph>svg{width:20px;height:20px}.lg-menu-content{flex-direction:column;padding:6px;display:flex;position:relative}.lg-menu-card:after{content:"";border-radius:inherit;pointer-events:none;opacity:0;background:linear-gradient(135deg,#ffffff1c,#ffffff06);transition:opacity .12s ease-out;position:absolute;inset:0}.lg-menu-card[data-pressed]:after{opacity:1}.lg-menu-plate{background:var(--lg-highlight);opacity:0;pointer-events:none;border-radius:14px;transition:transform .1s cubic-bezier(.2,.8,.2,1),opacity 80ms ease-out;position:absolute;top:0;left:0}.lg-menu-item{z-index:1;min-height:32px;color:inherit;font:inherit;text-align:left;cursor:pointer;background:0 0;border:0;border-radius:14px;align-items:center;gap:10px;padding:6px 12px;display:flex;position:relative}.lg-menu-icon{flex:none;justify-content:center;align-items:center;width:20px;height:20px;display:flex}.lg-menu-icon>svg{width:18px;height:18px}.lg-menu-item:focus-visible{outline-offset:-2px;background:var(--lg-highlight)}@media (hover:hover) and (pointer:fine){.lg-menu-item:hover:not(:disabled){background:var(--lg-highlight)}}.lg-menu-card[data-scrubbing] .lg-menu-item{background:0 0;outline:none}.lg-menu-item[data-destructive]{color:var(--lg-destructive)}.lg-menu-item:disabled{opacity:.38;cursor:default}.lg-menu-separator{border-top:.5px solid var(--lg-separator);flex:none;margin:7px 11px}@media (pointer:coarse){.lg-context-menu{-webkit-touch-callout:none;-webkit-user-select:none;user-select:none}}.lg-menu-card.lg-context-menu-card{z-index:20;background:0 0;border:0;outline:none;width:max-content;min-width:200px;max-width:min(320px,100vw - 16px);margin:0;padding:0;position:fixed;inset:auto;overflow:visible}.lg-context-menu-card .lg-menu-surface{left:0;right:auto}.lg-context-menu-card[data-x=end] .lg-menu-surface{left:auto;right:0}.lg-context-menu-card[data-y=end] .lg-menu-surface{top:auto;bottom:0}.lg-context-menu-card .lg-menu-content{transform-origin:0 0}.lg-context-menu-card[data-x=end] .lg-menu-content{transform-origin:100% 0}.lg-context-menu-card[data-y=end] .lg-menu-content{transform-origin:0 100%}.lg-context-menu-card[data-x=end][data-y=end] .lg-menu-content{transform-origin:100% 100%}.lg-context-menu-card[data-phase=ahead]{top:0;left:0}.lg-combobox{width:100%;max-width:360px;display:flex;position:relative}.lg-combobox-field.lg-input{max-width:none;padding-inline-end:40px}.lg-combobox-toggle{top:50%;width:28px;height:28px;color:var(--lg-foreground);opacity:.6;cursor:pointer;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:50%;place-items:center;margin-top:-14px;padding:0;display:grid;position:absolute;inset-inline-end:6px}.lg-combobox-toggle>svg{transition:transform .2s cubic-bezier(.2,.8,.2,1)}.lg-combobox-toggle[aria-expanded=true]>svg{transform:rotate(180deg)}.lg-combobox[data-disabled] .lg-combobox-toggle{opacity:.3;cursor:default}.lg-combobox-card{z-index:20;box-sizing:border-box;color:var(--lg-foreground);background:0 0;border:0;border-radius:20px;margin:0;padding:0;font-size:14px;position:fixed;inset:auto;overflow:visible}.lg-combobox-card>.lg-menu-surface{transform-origin:50% 0}.lg-combobox-card[data-side=top]>.lg-menu-surface,.lg-combobox-card[data-side=top]>.lg-combobox-list{transform-origin:50% 100%}.lg-combobox-card[data-phase=leaving]{pointer-events:none}.lg-combobox-card[data-phase=ahead]{opacity:.01;pointer-events:none}.lg-combobox-list{box-sizing:border-box;max-height:min(var(--lg-combobox-height,264px), var(--lg-combobox-room,264px));border-radius:inherit;overscroll-behavior:contain;transform-origin:50% 0;flex-direction:column;padding:6px;scroll-padding-block:6px;display:flex;position:relative;overflow-y:auto}.lg-combobox-list>.lg-menu-plate{width:calc(100% - 12px);left:6px}.lg-combobox-option{box-sizing:border-box;cursor:pointer;-webkit-user-select:none;user-select:none;border-radius:14px;flex:none;justify-content:space-between;align-items:center;gap:10px;min-height:32px;padding:6px 12px;display:flex;position:relative}.lg-combobox-option>span{text-overflow:ellipsis;white-space:nowrap;min-width:0;overflow:hidden}.lg-combobox-option>svg{flex:none}.lg-combobox-option[aria-disabled=true]{opacity:.38;cursor:default}.lg-combobox-empty{opacity:.6;padding:8px 12px}@media (prefers-reduced-motion:reduce){.lg-menu-plate{transition:opacity 80ms ease-out}.lg-menu-card,.lg-combobox-card{animation:.1s ease-out lg-menu-fade}}@keyframes lg-menu-fade{0%{opacity:0}}@media (prefers-reduced-transparency:reduce),(prefers-contrast:more){.lg-glass{background-color:canvas;background-image:linear-gradient(var(--lg-glass), var(--lg-glass));-webkit-backdrop-filter:none;backdrop-filter:none}.lg-switch-thumb,.lg-slider-thumb{-webkit-backdrop-filter:none;backdrop-filter:none}.lg-thumb-face{opacity:1!important}.lg-drawn{display:none}.lg-input[data-drawn] :is(input,.lg-input-icon){mix-blend-mode:normal;caret-color:auto}.lg-input[data-drawn] input::placeholder,.lg-input[data-drawn] .lg-input-icon{color:var(--lg-placeholder)}}@media (prefers-contrast:more){.lg-glass{outline:1px solid color-mix(in srgb, currentColor 55%, transparent);outline-offset:-1px}}.lg-sheet,.lg-dialog{width:100%;max-width:none;height:100%;max-height:none;color:var(--lg-foreground);background:0 0;border:0;margin:0;padding:0;position:fixed;inset:0;overflow:clip}.lg-sheet:not([open]),.lg-dialog:not([open]){display:none}:is(.lg-sheet,.lg-dialog)[data-ahead]:not([open]){opacity:.01;pointer-events:none;display:block}.lg-dialog[data-ahead]:not([open]){place-items:center;display:grid}[data-ahead]>.lg-sheet-panel{min-height:320px}[data-ahead]>.lg-dialog-card{min-height:150px}[data-ahead]>.lg-modal-card{min-height:320px}.lg-sheet::backdrop,.lg-dialog::backdrop{background:0 0}.lg-sheet-scrim,.lg-dialog-scrim{background:var(--lg-scrim,#0003);opacity:0;position:absolute;inset:0}.lg-sheet-panel.lg-glass{--lg-blur:16px;--lg-sheet-gap:8px;right:0;bottom:max(var(--lg-sheet-inset,var(--lg-sheet-gap)), env(safe-area-inset-bottom,0px));box-sizing:border-box;width:min(100% - 2 * var(--lg-sheet-inset,var(--lg-sheet-gap)), var(--lg-sheet-width,580px));max-height:calc(100% - 2 * var(--lg-sheet-inset,var(--lg-sheet-gap)) - 18px);border-radius:var(--lg-sheet-radius,36px);box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 12px 40px var(--lg-shadow);touch-action:none;will-change:transform;flex-direction:column;margin:0 auto;display:flex;position:absolute;left:0}@media (min-width:700px){.lg-sheet-panel.lg-glass{--lg-sheet-gap:20px}}.lg-sheet-panel.lg-glass[data-full-width]{--lg-sheet-tail:96px;bottom:calc(-1 * var(--lg-sheet-tail));width:auto;max-height:calc(100% - 24px + var(--lg-sheet-tail));padding-bottom:calc(var(--lg-sheet-tail) + env(safe-area-inset-bottom,0px));border-radius:var(--lg-sheet-radius,28px);margin:0}.lg-sheet-panel.lg-glass[data-rim]{box-shadow:0 12px 40px var(--lg-shadow)}.lg-sheet-panel[data-dragging]{cursor:grabbing;-webkit-user-select:none;user-select:none}.lg-sheet-handle{z-index:1;background:var(--lg-track);border-radius:2.5px;flex:none;order:-2;width:36px;height:5px;margin:6px auto 0;position:relative}.lg-sheet-bar{z-index:1;box-sizing:border-box;flex:none;order:-1;grid-template-columns:minmax(max-content,1fr) minmax(0,auto) minmax(max-content,1fr);align-items:center;column-gap:10px;min-height:52px;padding:6px 10px 0;display:grid;position:relative}.lg-sheet-bar>*{grid-row:1}.lg-sheet-handle+.lg-sheet-bar,.lg-sheet-scroll+.lg-sheet-bar{margin-top:-5px}.lg-sheet-bar .lg-sheet-title{color:inherit;letter-spacing:normal;text-align:center;text-overflow:ellipsis;text-transform:none;white-space:nowrap;border:0;grid-column:2;margin:0;padding:0;font-family:inherit;font-size:17px;font-style:normal;font-weight:600;line-height:22px;text-decoration:none;overflow:hidden}.lg-sheet-bar .lg-sheet-title:has(>:is(.lg-glass,.lg-segmented)){font-size:inherit;font-weight:400;line-height:inherit;overflow:visible}.lg-sheet-close,.lg-sheet-action{grid-column:3;justify-self:end}.lg-sheet-close[data-side=near],.lg-sheet-bar:has(>.lg-sheet-action)>.lg-sheet-close{grid-column:1;justify-self:start}button.lg-sheet-handle{z-index:2;cursor:grab;-webkit-tap-highlight-color:transparent;border:0;padding:0;position:relative}button.lg-sheet-handle:after{content:"";position:absolute;inset:-8px -40px -10px}button.lg-sheet-handle:focus-visible{outline:2px solid var(--lg-ring);outline-offset:3px}.lg-sheet-panel:has(>.lg-sheet-handle){--lg-sheet-over:11px}.lg-sheet-panel:has(>.lg-sheet-bar){--lg-sheet-over:52px}.lg-sheet-panel:has(>.lg-sheet-handle):has(>.lg-sheet-bar){--lg-sheet-over:58px}.lg-sheet-scroll.lg-scroll{--lg-edge-top-size:calc(var(--lg-sheet-over,0px) + 16px);margin-top:calc(-1 * var(--lg-sheet-over,0px));flex:1}.lg-sheet-panel:has(>.lg-sheet-bar)>.lg-sheet-scroll.lg-scroll{--lg-edge-top-size:var(--lg-sheet-over)}.lg-sheet-body{box-sizing:border-box;width:100%;max-width:var(--lg-sheet-width,580px);min-height:0;padding:calc(16px + var(--lg-sheet-over,0px)) 20px 20px;scroll-padding-top:var(--lg-sheet-over,0px);overscroll-behavior:contain;flex:1;margin:0 auto;overflow:hidden}.lg-sheet-panel[data-top] .lg-sheet-body{touch-action:pan-y;overflow-y:auto}.lg-dialog[open]{place-items:center;display:grid}.lg-dialog-card.lg-glass{--lg-blur:16px;box-sizing:border-box;width:min(100% - 32px, var(--lg-dialog-width,300px));border-radius:var(--lg-dialog-radius,26px);max-height:calc(100% - 32px);box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 16px 48px var(--lg-shadow);will-change:transform, opacity;flex-direction:column;padding:20px 16px 16px;font-size:13px;line-height:1.3;display:flex;overflow:auto}.lg-dialog-card.lg-glass[data-rim]{box-shadow:0 16px 48px var(--lg-shadow)}.lg-dialog[data-over]>.lg-dialog-card.lg-glass{--lg-glass:var(--lg-surface);--lg-blur:30px}.lg-dialog[data-over]>.lg-dialog-scrim{background:var(--lg-scrim-over,#0000005c)}.lg-dialog-card .lg-dialog-title{letter-spacing:0;border:0;margin:0 4px;padding:0;font-size:13px;font-weight:700;line-height:1.3}.lg-dialog-card .lg-dialog-description{color:var(--lg-foreground);margin:8px 4px 0;padding:0;font-size:13px;line-height:1.3}.lg-dialog-actions{gap:8px;margin-top:16px;display:flex}.lg-dialog-actions>*{flex:1;justify-content:center}.lg-dialog-actions>.lg-button.lg-glass[data-within]:not([data-variant=filled]){--lg-glass:var(--lg-dialog-action);--lg-glass-active:var(--lg-dialog-action-active)}.lg-dialog-actions:has(>:nth-child(3)){flex-direction:column}.lg-dialog-actions:has(>:nth-child(3))>*{flex:none}.lg-modal-card.lg-dialog-card.lg-glass{width:min(100% - 32px, var(--lg-modal-width,520px));max-height:min(100% - 64px, var(--lg-modal-height,100%));--lg-glass:var(--lg-surface);--lg-blur:30px;border-radius:var(--lg-modal-radius,16px);padding:0;font-size:15px;line-height:1.4;overflow:hidden}.lg-modal-scroll{flex:1}.lg-modal-body{overscroll-behavior:contain;flex:1;min-height:0;padding:20px;overflow:auto}.lg-modal-bar.lg-sheet-bar{z-index:1;min-height:48px;padding:0 10px;position:absolute;inset:0 0 auto}.lg-modal-bar.lg-sheet-bar:not(:has(>.lg-sheet-title>:is(.lg-glass,.lg-segmented))){grid-template-columns:auto minmax(0,1fr) auto}.lg-modal-bar .lg-sheet-title:not(:has(>:is(.lg-glass,.lg-segmented))){text-align:start;font-size:13px;font-weight:700;line-height:16px}.lg-modal-card:has(>.lg-modal-bar) .lg-modal-scroll{--lg-edge-top-size:48px}.lg-modal-card:has(>.lg-modal-bar) .lg-modal-body{padding-top:68px;scroll-padding-top:68px}.lg-modal-footer{flex-wrap:wrap;flex:none;justify-content:flex-end;gap:8px;padding:0 20px 20px;display:flex}.lg-scroll{--lg-edge-top:0;--lg-edge-top-size:24px;--lg-edge-bottom:0;--lg-edge-bottom-size:0px;flex-direction:column;min-height:0;display:flex;position:relative}.lg-scroll[data-soften=filter]{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=filter][data-foot]{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size), #000 calc(100% - var(--lg-edge-bottom-size)), #000c calc(100% - .85 * var(--lg-edge-bottom-size)), #00000080 calc(100% - .6 * var(--lg-edge-bottom-size)), #0006 100%)}.lg-scroll{--lg-scroll-around:var(--lg-glass)}@supports (color:rgb(from red r g b / calc(alpha * 2))){.lg-scroll[data-soften=filter]>:not(.lg-scroll-edge){--lg-glass:rgb(from var(--lg-scroll-around) r g b / calc(alpha * (2 - alpha)))}}.lg-scroll-edge{height:var(--lg-edge-top-size);pointer-events:none;display:none;position:absolute;inset:0 0 auto}.lg-scroll[data-soften=backdrop][data-under]>.lg-scroll-edge:not([data-foot]),.lg-scroll[data-soften=backdrop][data-over]>.lg-scroll-edge[data-foot]{display:block}.lg-scroll-edge[data-foot]{height:var(--lg-edge-bottom-size);inset:auto 0 0}.lg-sheet-scroll{border-radius:inherit}.lg-sheet-scroll>.lg-scroll-edge{border-start-start-radius:inherit;border-start-end-radius:inherit;overflow:hidden}.lg-scroll-edge>i{--lg-edge-blur:2px;--lg-edge-end:100%;--lg-edge-mask:linear-gradient(to bottom, #000 calc(var(--lg-edge-end) - 40%), transparent var(--lg-edge-end));opacity:var(--lg-edge-top);-webkit-backdrop-filter:blur(var(--lg-edge-blur));backdrop-filter:blur(var(--lg-edge-blur));-webkit-mask-image:var(--lg-edge-mask);-webkit-mask-image:var(--lg-edge-mask);mask-image:var(--lg-edge-mask);position:absolute;inset:0}.lg-scroll-edge[data-foot]>i{--lg-edge-mask:linear-gradient(to top, #000 calc(var(--lg-edge-end) - 40%), transparent var(--lg-edge-end));opacity:var(--lg-edge-bottom)}.lg-scroll-edge:not([data-bar],[data-foot]):after{content:"";opacity:calc(.7 * var(--lg-edge-top));background:linear-gradient(to bottom, var(--lg-scroll-around), transparent 90%);position:absolute;inset:0}.lg-scroll-edge>i:nth-child(2){--lg-edge-blur:4px;--lg-edge-end:92%}.lg-scroll-edge>i:nth-child(3){--lg-edge-blur:6px;--lg-edge-end:82%}.lg-scroll-edge>i:nth-child(4){--lg-edge-blur:10px;--lg-edge-end:70%}.lg-scroll[data-soften=backdrop]:has(>.lg-scroll-edge[data-bar])>:first-child{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=backdrop][data-foot]>:first-child{--lg-edge-fade:linear-gradient(to top, #0006 0, #00000080 calc(.6 * var(--lg-edge-bottom-size)), #000c calc(.85 * var(--lg-edge-bottom-size)), #000 var(--lg-edge-bottom-size));-webkit-mask-image:var(--lg-edge-fade);-webkit-mask-image:var(--lg-edge-fade);mask-image:var(--lg-edge-fade)}.lg-scroll[data-soften=backdrop][data-foot]:has(>.lg-scroll-edge[data-bar])>:first-child{--lg-edge-fade:linear-gradient(to bottom, #0006 0, #00000080 calc(.6 * var(--lg-edge-top-size)), #000c calc(.85 * var(--lg-edge-top-size)), #000 var(--lg-edge-top-size), #000 calc(100% - var(--lg-edge-bottom-size)), #000c calc(100% - .85 * var(--lg-edge-bottom-size)), #00000080 calc(100% - .6 * var(--lg-edge-bottom-size)), #0006 100%)}.lg-scroll[data-soften]>:first-child{scrollbar-width:none}.lg-scroll[data-soften]>:first-child::-webkit-scrollbar{display:none}.lg-scroller{inset-block:var(--lg-edge-top-size) var(--lg-edge-bottom-size);overscroll-behavior:contain;outline:none;min-width:16px;display:none;position:absolute;inset-inline-end:0;overflow:hidden scroll}.lg-scroll[data-soften]>.lg-scroller{display:block}.lg-scroller>i{width:1px;display:block}.lg-scroll[data-soften]>:first-child{margin-inline-end:var(--lg-scroll-gutter,0px)}.lg-scroll-area{flex:1}.lg-scroll-view{flex:1;min-height:0;overflow:hidden auto}.lg-scroll-area[data-bar]>.lg-scroll-view{padding-top:var(--lg-edge-top-size);scroll-padding-top:var(--lg-edge-top-size)}.lg-scroll-area[data-foot]>.lg-scroll-view{padding-bottom:var(--lg-edge-bottom-size);scroll-padding-bottom:var(--lg-edge-bottom-size)}.lg-sidebar-wrapper{--lg-sidebar-inset:8px;box-sizing:border-box;width:100%;min-height:100svh;display:flex;position:relative}.lg-sidebar-inset{flex-direction:column;flex:1;min-width:0;display:flex;position:relative}@property --lg-sidebar-trigger-room{syntax:"<length>";inherits:true;initial-value:0}.lg-sidebar-wrapper,.lg-sidebar{--lg-sidebar-open:.45s cubic-bezier(.25, .8, .3, 1);--lg-sidebar-close:.33s cubic-bezier(.15, .75, .25, 1);--lg-sidebar-ease:var(--lg-sidebar-open);--lg-sidebar-room:calc(var(--lg-sidebar-width,240px) + var(--lg-sidebar-inset,0px))}.lg-sidebar{box-sizing:border-box;width:calc(var(--lg-sidebar-room) + 4px);padding:var(--lg-sidebar-inset,0px);transition:width var(--lg-sidebar-ease), padding var(--lg-sidebar-ease);flex:none;justify-content:flex-end;margin-inline-end:-4px;padding-inline-end:4px;display:flex;overflow:clip}@supports (transition-timing-function:linear(0, 1)){.lg-sidebar-wrapper,.lg-sidebar{--lg-sidebar-open:.45s linear(0, .066, .203, .356, .497, .617, .714, .789, .847, .89, .922, .945, .962, .974, .982, .988, .992, .995, .998, .999, 1);--lg-sidebar-close:.33s linear(0, .148, .267, .385, .481, .578, .652, .726, .778, .83, .867, .896, .919, .941, .956, .967, .978, .985, .993, 1)}}.lg-sidebar[data-state=collapsed]{--lg-sidebar-ease:var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=icon]),.lg-sidebar[data-state=collapsed][data-collapsible=icon]{--lg-sidebar-room:calc(var(--lg-sidebar-width-icon,50px) + var(--lg-sidebar-inset,0px))}.lg-sidebar[data-side=end]{padding-inline:4px var(--lg-sidebar-inset,0px);justify-content:flex-start;margin-inline:-4px 0}.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]{width:0;margin-inline:0;padding-inline:0}.lg-sidebar[data-state=collapsed][data-collapsible=icon]{width:calc(var(--lg-sidebar-width-icon,50px) + var(--lg-sidebar-inset,0px) + 4px)}.lg-sidebar-wrapper>.lg-sidebar:not([data-mobile]){z-index:10;width:calc(var(--lg-sidebar-width,240px) + var(--lg-sidebar-inset,0px) + 24px);padding:var(--lg-sidebar-inset,0px);pointer-events:none;justify-content:flex-start;margin:0;padding-inline-end:24px;transition:none;position:absolute;inset-block:0;inset-inline-start:0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end]:not([data-mobile]){padding-inline:24px var(--lg-sidebar-inset,0px);justify-content:flex-end;inset-inline:auto 0}.lg-sidebar-wrapper>.lg-sidebar:not([data-mobile])>.lg-sidebar-panel{pointer-events:auto}.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])>.lg-sidebar-panel,.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):dir(rtl)>.lg-sidebar-panel{translate:calc(100% + var(--lg-sidebar-inset,0px) + 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):dir(rtl)>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}@supports not selector(:dir(rtl)){.lg-sidebar-wrapper>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):is([dir=rtl],[dir=rtl] *)>.lg-sidebar-panel{translate:calc(100% + var(--lg-sidebar-inset,0px) + 1px) 0}.lg-sidebar-wrapper>.lg-sidebar[data-side=end][data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]):is([dir=rtl],[dir=rtl] *)>.lg-sidebar-panel{translate:calc(-100% - var(--lg-sidebar-inset,0px) - 1px) 0}}@property --lg-sidebar-gone{syntax:"<number>";inherits:false;initial-value:0}.lg-sidebar-bar{--lg-sidebar-gone:0;--lg-sidebar-span:var(--lg-sidebar-width,240px);--lg-sidebar-slide:calc(var(--lg-sidebar-span) + var(--lg-sidebar-inset,0px) + 1px);--lg-sidebar-trigger-at:max(var(--lg-sidebar-trigger-offset,calc(var(--lg-sidebar-inset,0px) + 8px)), calc(var(--lg-sidebar-inset,0px) + var(--lg-sidebar-span) - 44px - var(--lg-sidebar-gone) * var(--lg-sidebar-slide)));z-index:1;inset-block:calc(var(--lg-sidebar-inset,0px) + 8px);pointer-events:none;transition:--lg-sidebar-gone var(--lg-sidebar-ease);align-items:flex-start;display:flex;position:absolute;inset-inline-start:var(--lg-sidebar-trigger-at)}.lg-sidebar[data-side=end]>.lg-sidebar-bar{inset-inline:auto var(--lg-sidebar-trigger-at)}.lg-sidebar[data-mobile]>.lg-sidebar-bar{--lg-sidebar-span:min(var(--lg-sidebar-width-mobile,280px), 100% - 2 * var(--lg-sidebar-inset,0px));--lg-sidebar-slide:calc(var(--lg-sidebar-span) + var(--lg-sidebar-inset,0px))}.lg-sidebar[data-state=collapsed]:is([data-collapsible=offcanvas],[data-mobile])>.lg-sidebar-bar{--lg-sidebar-gone:1}.lg-sidebar[data-collapsible=icon]:not([data-mobile])>.lg-sidebar-bar{transition:inset var(--lg-sidebar-ease)}.lg-sidebar[data-state=collapsed][data-collapsible=icon]:not([data-mobile])>.lg-sidebar-bar{inset-inline-start:calc(var(--lg-sidebar-inset,0px) + (var(--lg-sidebar-width-icon,50px) - 36px) / 2)}.lg-sidebar[data-state=collapsed][data-collapsible=icon][data-side=end]:not([data-mobile])>.lg-sidebar-bar{inset-inline:auto calc(var(--lg-sidebar-inset,0px) + (var(--lg-sidebar-width-icon,50px) - 36px) / 2)}.lg-sidebar-bar>.lg-sidebar-trigger{top:calc(var(--lg-sidebar-inset,0px) + 8px);pointer-events:auto;width:36px;height:36px;position:sticky}.lg-sidebar-trigger.lg-button{transition:none}.lg-sidebar-trigger.lg-button:is(:active,[data-pressed]){background-color:var(--lg-glass);background-image:linear-gradient(var(--lg-selection), var(--lg-selection)), var(--lg-rim,none)}@media (hover:hover) and (pointer:fine){.lg-sidebar-trigger.lg-button:hover:not(:active,[data-pressed]){background-color:var(--lg-glass);background-image:linear-gradient(var(--lg-hover), var(--lg-hover)), var(--lg-rim,none)}}.lg-sidebar-trigger-slot{flex:none;align-self:flex-end;width:34px;height:34px}@property --lg-sidebar-away{syntax:"<number>";inherits:false;initial-value:0}@property --lg-sidebar-edge{syntax:"<length>";inherits:false;initial-value:0}.lg-sidebar-wrapper{--lg-sidebar-away:0;--lg-sidebar-trigger-room:0px;transition:--lg-sidebar-away var(--lg-sidebar-open)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-away:1;transition:--lg-sidebar-away var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-trigger-room:max(0px, 44px - var(--lg-sidebar-room) * (1 - var(--lg-sidebar-away)))}@supports (width:round(down, 1.5px, 1px)){.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-pixel:1px;--lg-sidebar-edge:calc(var(--lg-sidebar-room) * (1 - var(--lg-sidebar-away)));--lg-sidebar-trigger-room:max(0px, 44px - max(round(down, var(--lg-sidebar-edge), var(--lg-sidebar-pixel)), min(var(--lg-sidebar-pixel), var(--lg-sidebar-edge) * 1000)))}@media (-webkit-min-device-pixel-ratio:2),(min-resolution:2x){.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-collapsible=offcanvas]:not([data-mobile])){--lg-sidebar-pixel:.5px}}}.lg-sidebar-wrapper:has(>.lg-sidebar[data-trigger][data-mobile]){--lg-sidebar-trigger-room:44px}.lg-sidebar-wrapper>.lg-sidebar-inset{transition:border-width var(--lg-sidebar-ease);border:0 solid #0000}.lg-sidebar-wrapper[data-resizing],.lg-sidebar-wrapper[data-resizing]>.lg-sidebar,.lg-sidebar-wrapper[data-resizing]>.lg-sidebar>*,.lg-sidebar-wrapper[data-resizing]>.lg-sidebar-inset,.lg-sidebar-wrapper[data-resizing] .lg-sidebar-trigger>svg{transition:none!important;animation:none!important}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed])>.lg-sidebar-inset{--lg-sidebar-ease:var(--lg-sidebar-close)}.lg-sidebar-wrapper:has(>.lg-sidebar:not([data-mobile],[data-side=end]))>.lg-sidebar-inset{border-inline-start-width:var(--lg-sidebar-room)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-side=end]:not([data-mobile]))>.lg-sidebar-inset{border-inline-end-width:var(--lg-sidebar-room)}.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile]))>.lg-sidebar-inset{border-inline-width:0}.lg-sidebar-panel.lg-glass{--lg-blur:16px;background-color:var(--lg-sidebar-glass);top:var(--lg-sidebar-inset,0px);box-sizing:border-box;width:var(--lg-sidebar-width,240px);max-height:calc(100svh - 2 * var(--lg-sidebar-inset,0px));border-radius:var(--lg-sidebar-radius,16px);color:var(--lg-foreground);transition:width var(--lg-sidebar-ease), translate var(--lg-sidebar-ease), visibility 0s;outline:none;flex-direction:column;flex:none;font-size:13px;line-height:1.25;display:flex;position:sticky}.lg-sidebar-wrapper>.lg-sidebar>.lg-sidebar-panel.lg-glass{align-self:flex-start;height:100%}.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas] .lg-sidebar-panel{visibility:hidden;transition-delay:0s,0s,.33s}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-panel{width:var(--lg-sidebar-width-icon,50px)}.lg-sidebar[data-mobile],.lg-sidebar[data-mobile][data-state=collapsed][data-collapsible]{z-index:20;width:auto;padding:var(--lg-sidebar-inset,0px);pointer-events:none;justify-content:flex-start;margin:0;transition:none;position:absolute;inset:0}.lg-sidebar[data-mobile][data-side=end],.lg-sidebar[data-mobile][data-state=collapsed][data-collapsible][data-side=end]{justify-content:flex-end}.lg-sidebar[data-mobile] .lg-sidebar-panel.lg-glass{width:min(var(--lg-sidebar-width-mobile,280px), 100%);pointer-events:auto;transition:translate var(--lg-sidebar-ease), visibility 0s}.lg-sidebar[data-mobile][data-state=collapsed] .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0;transition-delay:0s,.35s}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end] .lg-sidebar-panel.lg-glass,.lg-sidebar[data-mobile][data-state=collapsed]:dir(rtl) .lg-sidebar-panel.lg-glass{translate:calc(100% + var(--lg-sidebar-inset,0px)) 0}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end]:dir(rtl) .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0}@supports not selector(:dir(rtl)){.lg-sidebar[data-mobile][data-state=collapsed]:is([dir=rtl],[dir=rtl] *) .lg-sidebar-panel.lg-glass{translate:calc(100% + var(--lg-sidebar-inset,0px)) 0}.lg-sidebar[data-mobile][data-state=collapsed][data-side=end]:is([dir=rtl],[dir=rtl] *) .lg-sidebar-panel.lg-glass{translate:calc(-100% - var(--lg-sidebar-inset,0px)) 0}}.lg-sidebar-scrim{pointer-events:auto;transition:opacity .3s var(--lg-ease);background:#0003;position:absolute;inset:0}.lg-sidebar[data-state=collapsed] .lg-sidebar-scrim{opacity:0;pointer-events:none}.lg-sidebar-header,.lg-sidebar-footer{flex-direction:column;flex:none;gap:8px;padding:10px;display:flex}.lg-sidebar-content{overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:color-mix(in srgb, currentColor 30%, transparent) transparent;flex-direction:column;flex:1;gap:14px;min-height:0;padding:10px;display:flex;overflow:hidden auto}.lg-sidebar-header+.lg-sidebar-content{padding-top:0}.lg-sidebar-panel:has(>.lg-scroll-area[data-bar])>.lg-sidebar-header{z-index:1;position:absolute;inset:0 0 auto}.lg-sidebar-panel:has(>.lg-scroll-area[data-foot])>.lg-sidebar-footer{z-index:1;position:absolute;inset:auto 0 0}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-view>.lg-sidebar-content{flex:none;overflow:visible}.lg-sidebar-panel>.lg-scroll-area[data-bar]>.lg-scroll-view>.lg-sidebar-content{padding-top:0}.lg-sidebar-panel>.lg-scroll-area{border-radius:inherit}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-edge{border-start-start-radius:inherit;border-start-end-radius:inherit;overflow:hidden}.lg-sidebar-panel>.lg-scroll-area>.lg-scroll-edge[data-foot]{border-start-start-radius:0;border-start-end-radius:0;border-end-end-radius:inherit;border-end-start-radius:inherit}.lg-sidebar-panel.lg-glass:has(>.lg-scroll-area[data-soften=backdrop]){-webkit-backdrop-filter:none;backdrop-filter:none;background-color:#0000;background-image:none}.lg-sidebar-panel.lg-glass:has(>.lg-scroll-area[data-soften=backdrop]):before{content:"";z-index:-1;border-radius:inherit;background-color:var(--lg-sidebar-glass);background-image:var(--lg-rim,none);-webkit-backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));backdrop-filter:blur(var(--lg-blur,3px)) var(--lg-filter,var(--lg-finish));pointer-events:none;background-size:100% 100%;position:absolute;inset:0}.lg-sidebar-panel>.lg-scroll-area>.lg-scroller{scrollbar-width:thin;scrollbar-color:color-mix(in srgb, currentColor 30%, transparent) transparent}.lg-sidebar[data-collapsible=icon] :is(.lg-sidebar-header,.lg-sidebar-footer,.lg-sidebar-content){transition:padding var(--lg-sidebar-ease)}.lg-sidebar-separator{background:var(--lg-separator);border:0;flex:none;height:1px;margin:0 10px}.lg-sidebar-group{flex-direction:column;flex:none;min-width:0;display:flex;position:relative}.lg-sidebar-group-label{box-sizing:border-box;width:100%;height:24px;color:var(--lg-muted);font:inherit;text-align:start;white-space:nowrap;cursor:default;-webkit-tap-highlight-color:transparent;transition:height var(--lg-sidebar-ease), opacity .2s var(--lg-ease);background:0 0;border:0;border-radius:6px;flex:none;align-items:center;gap:4px;margin:0;padding:0 8px;font-size:11px;font-weight:600;display:flex}.lg-sidebar-group-label>span{text-overflow:ellipsis;flex:1;min-width:0;overflow:hidden}.lg-sidebar-chevron{transition:rotate .25s cubic-bezier(.32, .72, 0, 1), opacity .15s var(--lg-ease);flex:none}.lg-sidebar-chevron:dir(rtl){scale:-1 1}@supports not selector(:dir(rtl)){.lg-sidebar-chevron:is([dir=rtl],[dir=rtl] *){scale:-1 1}}[aria-expanded=true]>.lg-sidebar-chevron{rotate:90deg}[aria-expanded=true]>.lg-sidebar-chevron:dir(rtl){rotate:-90deg}@supports not selector(:dir(rtl)){[aria-expanded=true]>.lg-sidebar-chevron:is([dir=rtl],[dir=rtl] *){rotate:-90deg}}@media (hover:hover) and (pointer:fine){.lg-sidebar-group-label[aria-expanded=true]:not(:hover,:focus-visible)>.lg-sidebar-chevron{opacity:0}}.lg-sidebar-group-action,.lg-sidebar-menu-action,.lg-sidebar-menu-disclosure{width:22px;height:22px;color:var(--lg-muted);font:inherit;cursor:default;-webkit-tap-highlight-color:transparent;background:0 0;border:0;border-radius:6px;place-items:center;margin:0;padding:0;display:grid;position:absolute;inset-inline-end:4px}.lg-sidebar-group-action{top:1px}.lg-sidebar-menu-action,.lg-sidebar-menu-disclosure{top:4px}.lg-sidebar-group:has(>.lg-sidebar-group-action)>.lg-sidebar-group-label{padding-inline-end:30px}.lg-sidebar-group-action>svg,.lg-sidebar-menu-action>svg{width:14px;height:14px}@media (hover:hover) and (pointer:fine){.lg-sidebar-group-action:hover,.lg-sidebar-menu-action:hover,.lg-sidebar-menu-disclosure:hover,button.lg-sidebar-group-label:hover{color:var(--lg-foreground)}.lg-sidebar-group-action:hover,.lg-sidebar-menu-action:hover,.lg-sidebar-menu-disclosure:hover{background:var(--lg-highlight)}.lg-sidebar-menu-action[data-hover]{opacity:0}.lg-sidebar-menu-item:hover>.lg-sidebar-menu-action[data-hover],.lg-sidebar-menu-item:focus-within>.lg-sidebar-menu-action[data-hover],.lg-sidebar-menu-action[data-hover][aria-expanded=true]{opacity:1}}.lg-sidebar-collapse{transition:grid-template-rows .35s cubic-bezier(.32, .72, 0, 1), opacity .25s var(--lg-ease), visibility 0s;grid-template-rows:1fr;display:grid}.lg-sidebar-collapse>*{min-height:0;overflow:hidden}.lg-sidebar-collapse[data-lg-collapsed]{opacity:0;visibility:hidden;grid-template-rows:0fr;transition-delay:0s,0s,.35s}.lg-sidebar-panel .lg-sidebar-menu,.lg-sidebar-panel .lg-sidebar-menu-sub{flex-direction:column;gap:2px;min-width:0;margin:0;padding:0;list-style:none;display:flex}.lg-sidebar-panel .lg-sidebar-menu-item,.lg-sidebar-panel .lg-sidebar-menu-sub-item{margin:0;padding:0;list-style:none;position:relative}.lg-sidebar-panel .lg-sidebar-menu-sub{padding:2px 0 0;padding-inline-start:26px}.lg-sidebar-menu-button,.lg-sidebar-menu-sub-button{box-sizing:border-box;width:100%;min-height:30px;color:inherit;font:inherit;text-align:start;cursor:default;-webkit-tap-highlight-color:transparent;transition:width var(--lg-sidebar-ease), padding var(--lg-sidebar-ease);background:0 0;border:0;border-radius:8px;align-items:center;gap:8px;margin:0;padding:4px 8px;font-weight:500;text-decoration:none;display:flex;overflow:hidden}.lg-sidebar-menu-button[data-size=sm],.lg-sidebar-menu-sub-button{min-height:24px;padding-block:2px;font-size:12px}.lg-sidebar-menu-button[data-size=lg]{border-radius:10px;gap:10px;min-height:46px;padding:6px 8px}.lg-sidebar-menu-button>svg,.lg-sidebar-menu-button>img,.lg-sidebar-menu-sub-button>svg,.lg-sidebar-menu-sub-button>img{flex:none}.lg-sidebar-menu-button>svg,.lg-sidebar-menu-sub-button>svg{width:18px;height:18px;color:var(--lg-sidebar-icon,var(--lg-fill))}.lg-sidebar-menu-button>span:last-child,.lg-sidebar-menu-sub-button>span:last-child{text-overflow:ellipsis;white-space:nowrap;flex:1;min-width:0;overflow:hidden}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-button{padding-inline-end:30px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-badge)>.lg-sidebar-menu-button{padding-inline-end:38px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-badge):has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-button{padding-inline-end:62px}.lg-sidebar-menu-item:has(>.lg-sidebar-menu-action,>.lg-sidebar-menu-disclosure)>.lg-sidebar-menu-badge{inset-inline-end:32px}.lg-sidebar-menu-badge{top:0;height:30px;color:var(--lg-muted);font-variant-numeric:tabular-nums;pointer-events:none;align-items:center;font-size:12px;display:flex;position:absolute;inset-inline-end:10px}@media (hover:hover) and (pointer:fine){.lg-sidebar-menu-button:hover,.lg-sidebar-menu-sub-button:hover{background:var(--lg-highlight)}}.lg-sidebar-menu-button[data-active],.lg-sidebar-menu-sub-button[data-active]{background:var(--lg-sidebar-selection,var(--lg-selection));color:var(--lg-sidebar-selection-foreground,inherit)}.lg-sidebar-menu-button[data-active]>svg,.lg-sidebar-menu-sub-button[data-active]>svg{color:var(--lg-sidebar-selection-foreground,var(--lg-sidebar-icon,var(--lg-fill)))}.lg-sidebar-menu-button[data-active]~.lg-sidebar-menu-badge,.lg-sidebar-menu-button[data-active]~.lg-sidebar-menu-disclosure{color:var(--lg-sidebar-selection-foreground,var(--lg-muted))}.lg-sidebar-menu-button:focus-visible,.lg-sidebar-menu-sub-button:focus-visible,.lg-sidebar-group-label:focus-visible,.lg-sidebar-group-action:focus-visible,.lg-sidebar-menu-action:focus-visible,.lg-sidebar-menu-disclosure:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] :is(.lg-sidebar-header,.lg-sidebar-footer,.lg-sidebar-content){padding-inline:8px;overflow-x:hidden}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-menu-button{width:34px;padding-inline:8px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-menu-button[data-size=lg]{padding-inline:1px}.lg-sidebar[data-state=collapsed][data-collapsible=icon] .lg-sidebar-group-label{opacity:0;pointer-events:none}.lg-sidebar[data-state=collapsed][data-collapsible=icon] :is(.lg-sidebar-group-action,.lg-sidebar-menu-action,.lg-sidebar-menu-badge,.lg-sidebar-menu-disclosure,.lg-sidebar-menu-sub){display:none}.lg-sidebar-tooltip.lg-glass{--lg-blur:12px;z-index:60;color:var(--lg-foreground);white-space:nowrap;pointer-events:none;animation:lg-sidebar-tip .15s var(--lg-ease);border-radius:9px;padding:5px 10px;font-size:12px;font-weight:500;line-height:1.3;position:fixed;translate:0 -50%}@keyframes lg-sidebar-tip{0%{opacity:0}}@media (prefers-reduced-motion:reduce){.lg-sidebar,.lg-sidebar-wrapper>.lg-sidebar-inset,.lg-sidebar-bar,.lg-sidebar-panel.lg-glass,.lg-sidebar[data-mobile] .lg-sidebar-panel.lg-glass,.lg-sidebar-collapse,.lg-sidebar-group-label,.lg-sidebar-menu-button,.lg-sidebar-chevron{transition-duration:0s;transition-delay:0s}.lg-sidebar-wrapper,.lg-sidebar-wrapper:has(>.lg-sidebar[data-state=collapsed][data-collapsible=offcanvas]:not([data-mobile])){transition-duration:0s}}.lg-toolbar{min-width:0;color:var(--lg-foreground);align-items:center;gap:8px;font-size:13px;display:flex}.lg-toolbar-spacer{flex:1}.lg-toolbar-slot{align-items:center;min-width:0;display:flex}.lg-toolbar-slot:has(>.lg-toolbar-title){flex:0 auto}.lg-toolbar-title{flex-direction:column;min-width:0;padding-inline:4px;line-height:1.2;display:flex}.lg-toolbar-title-text,.lg-toolbar-subtitle{text-overflow:ellipsis;white-space:nowrap;overflow:hidden}.lg-toolbar-title-text{font-size:15px;font-weight:600}.lg-toolbar-subtitle{color:var(--lg-muted);font-size:11px;font-weight:400}.lg-toolbar-group.lg-glass{height:36px;box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 2px 8px var(--lg-drop);touch-action:manipulation;will-change:scale, translate;--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;border-radius:18px;flex:none;align-items:center;gap:4px;padding:0 4px;display:flex}.lg-toolbar-group.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-toolbar .lg-input{border-radius:18px;height:36px}.lg-toolbar .lg-input-clear{margin-inline-end:-12px}.lg-toolbar-item{box-sizing:border-box;min-width:36px;height:28px;color:inherit;font:inherit;cursor:default;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;background:0 0;border:0;border-radius:14px;place-items:center;margin:0;padding:0 8px;font-weight:500;text-decoration:none;display:grid}.lg-toolbar-item>svg{width:18px;height:18px}.lg-toolbar-item:only-child{border-radius:18px;height:36px;margin-inline:-4px}.lg-toolbar-item:only-child:not([aria-label]){padding-inline:14px}.lg-toolbar-item[aria-pressed=true],.lg-toolbar-item:is(:active,[data-pressed]):not(:disabled){background-color:var(--lg-selection)}@media (hover:hover) and (pointer:fine){.lg-toolbar-item:hover:not(:disabled){background-image:linear-gradient(var(--lg-hover), var(--lg-hover))}}.lg-toolbar-item:disabled{opacity:.35}.lg-toolbar-item:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-checkbox,.lg-radio input{box-sizing:border-box;background:var(--lg-rail) center / 100% no-repeat;width:20px;height:20px;-webkit-backdrop-filter:blur(8px) saturate(var(--lg-field-saturate));backdrop-filter:blur(8px) saturate(var(--lg-field-saturate));box-shadow:inset 0 0 0 .5px var(--lg-edge), 0 0 0 .5px var(--lg-field-outline);vertical-align:middle;appearance:none;-webkit-tap-highlight-color:transparent;border:0;flex:none;margin:0;transition:background-color .12s,scale .12s}.lg-glass :is(.lg-checkbox,.lg-radio input){-webkit-backdrop-filter:none;backdrop-filter:none}.lg-checkbox{border-radius:6px}.lg-radio input{border-radius:50%}.lg-checkbox:active:not(:disabled),.lg-radio input:active:not(:disabled){scale:.92}.lg-checkbox:is(:checked,:indeterminate),.lg-radio input:checked{background-color:var(--lg-fill);box-shadow:none}.lg-checkbox:checked{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m5.5 10.5 3 3 6-7'/%3E%3C/svg%3E")}.lg-checkbox:indeterminate{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round'%3E%3Cpath d='M5.5 10h9'/%3E%3C/svg%3E")}.lg-radio input:checked{background-image:radial-gradient(circle,#fff 0 3.5px,#0000 4px)}.lg-checkbox:disabled,.lg-radio[data-disabled]{opacity:.4}.lg-checkbox:focus-visible,.lg-radio input:focus-visible{outline:2px solid var(--lg-ring);outline-offset:2px}.lg-radio-group{color:var(--lg-foreground);flex-direction:column;gap:10px;font-size:14px;display:flex}.lg-radio-group[data-orientation=horizontal]{flex-direction:row;gap:16px}.lg-radio{align-items:center;gap:8px;display:inline-flex}.lg-stepper.lg-glass{height:var(--lg-control-size,32px);border-radius:calc(var(--lg-control-size,32px) / 2);color:var(--lg-foreground);align-items:center;display:inline-flex}.lg-stepper button{width:calc(var(--lg-control-size,32px) + 12px);border-radius:inherit;height:100%;color:inherit;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent;background:0 0;border:0;place-items:center;margin:0;padding:0;display:grid}.lg-stepper button+button{background:linear-gradient(var(--lg-separator), var(--lg-separator)) left center / 1px 16px no-repeat}.lg-stepper button:is(:active,[data-pressed]):not(:disabled,[aria-disabled=true]){background-color:var(--lg-highlight)}.lg-stepper button:is(:disabled,[aria-disabled=true]){color:var(--lg-muted);cursor:default}.lg-stepper-value{clip-path:inset(50%);white-space:nowrap;width:1px;height:1px;position:absolute;overflow:hidden}.lg-stepper button:focus-visible{outline:2px solid var(--lg-ring);outline-offset:-2px}.lg-stepper svg,.lg-select svg{fill:none;stroke:currentColor;stroke-width:1.8px;stroke-linecap:round;stroke-linejoin:round;width:16px;height:16px}.lg-select.lg-glass{height:var(--lg-control-size,40px);border-radius:calc(var(--lg-control-size,40px) / 2);color:var(--lg-foreground);--lg-glass:var(--lg-field-glass);--lg-saturate:var(--lg-field-saturate);--lg-gain:var(--lg-field-gain);--lg-rim-shine:var(--lg-field-shine);--lg-rim-lit:along;align-items:center;transition:background-color .2s;display:inline-flex;position:relative}.lg-select.lg-glass[data-rim]{box-shadow:inset 0 4px 10px var(--lg-field-inner), 0 0 0 .5px var(--lg-field-outline), 1.5px 0 0 -.5px var(--lg-field-shade), -1.5px 0 0 -.5px var(--lg-field-shade), 0 1px 3px var(--lg-drop)}.lg-select select{height:100%;padding:0 36px 0 var(--lg-control-pad,16px);border-radius:inherit;color:inherit;font:inherit;font-size:var(--lg-control-font,14px);cursor:pointer;appearance:none;background:0 0;border:0;outline:0;margin:0}.lg-select svg{color:var(--lg-muted);pointer-events:none;position:absolute;right:12px}@supports (-webkit-touch-callout:none){.lg-input input,.lg-select select{font-size:max(16px, var(--lg-control-font,14px))}}.lg-select:has(select:focus-visible){outline:2px solid var(--lg-ring);outline-offset:2px}.lg-select[data-disabled]{opacity:.4}.lg-progress{background:var(--lg-rail);border-radius:3px;width:100%;max-width:360px;height:6px;overflow:hidden}.lg-progress-fill{border-radius:inherit;background:var(--lg-fill);width:100%;height:100%;transform:translateX(calc((var(--lg-progress,0) - 1) * 100%));transition:transform .2s var(--lg-ease);display:block}.lg-progress:dir(rtl) .lg-progress-fill{transform:translateX(calc((1 - var(--lg-progress,0)) * 100%))}@supports not selector(:dir(rtl)){.lg-progress:is([dir=rtl],[dir=rtl] *) .lg-progress-fill{transform:translateX(calc((1 - var(--lg-progress,0)) * 100%))}}.lg-progress[data-indeterminate] .lg-progress-fill{width:40%;animation:1.4s ease-in-out infinite lg-progress;transform:none}@keyframes lg-progress{0%{translate:-100%}to{translate:250%}}@media (prefers-reduced-motion:reduce){.lg-progress[data-indeterminate] .lg-progress-fill{width:100%;animation:2s ease-in-out infinite alternate lg-progress-pulse}}@keyframes lg-progress-pulse{0%{opacity:.35}to{opacity:1}}.lg-spinner{width:var(--lg-spinner-size,20px);height:var(--lg-spinner-size,20px);vertical-align:middle;flex:none;display:inline-block;position:relative}.lg-spinner[data-size=sm]{--lg-spinner-size:16px}.lg-spinner[data-size=md]{--lg-spinner-size:20px}.lg-spinner[data-size=lg]{--lg-spinner-size:32px}.lg-spinner>span{opacity:.05;transform-origin:50% 166.667%;background:currentColor;border-radius:999px;width:12.5%;height:30%;animation:.8s linear infinite lg-spinner;position:absolute;top:0;left:43.75%}.lg-spinner>span:first-child{animation-delay:-.8s}.lg-spinner>span:nth-child(2){animation-delay:-.7s;transform:rotate(45deg)}.lg-spinner>span:nth-child(3){animation-delay:-.6s;transform:rotate(90deg)}.lg-spinner>span:nth-child(4){animation-delay:-.5s;transform:rotate(135deg)}.lg-spinner>span:nth-child(5){animation-delay:-.4s;transform:rotate(180deg)}.lg-spinner>span:nth-child(6){animation-delay:-.3s;transform:rotate(225deg)}.lg-spinner>span:nth-child(7){animation-delay:-.2s;transform:rotate(270deg)}.lg-spinner>span:nth-child(8){animation-delay:-.1s;transform:rotate(315deg)}@keyframes lg-spinner{0%{opacity:.05}12.5%{opacity:.6}to{opacity:.05}}@media (forced-colors:active){.lg-checkbox,.lg-radio input{appearance:auto;box-shadow:none;background:0 0}.lg-progress{forced-color-adjust:none;background:canvas;border:1px solid canvastext}.lg-combobox-card{background:canvas;border:1px solid canvastext}.lg-combobox-option[data-active]{forced-color-adjust:none;color:highlighttext;background:highlight}.lg-progress-fill{background:highlight}.lg-switch,.lg-slider,.lg-segmented,.lg-tab-bar{forced-color-adjust:none}.lg-switch,.lg-segmented,.lg-tab-bar{outline:1px solid buttontext}.lg-switch:focus-visible{outline:2px solid highlight}.lg-tab:focus-visible,.lg-slider:has(input:focus-visible) .lg-slider-thumb{outline-color:highlight}}.lg-glass.lg-glass[data-within]{--lg-glass:var(--lg-within);--lg-glass-active:var(--lg-within-active);-webkit-backdrop-filter:none;backdrop-filter:none}.lg-segmented>.lg-tab-bar-glass[data-within]{background-image:var(--lg-rim,none)}`;
function rt(...r) {
  return r.filter(Boolean).join(" ");
}
const xr = typeof document > "u" ? T.useEffect : T.useLayoutEffect, ln = /* @__PURE__ */ new Set();
let nf = -1 / 0;
const _y = () => ln.size > 0 && kd(nf, 250);
function kd(r, s) {
  const o = Date.now() - r;
  return o >= 0 && o < s;
}
let Es = 0, Bd = 0;
function My(r, s) {
  const o = r.value - r.target, c = r.velocity, u = r.damping / 2, g = u * u - r.stiffness;
  if (Math.abs(g) < 1e-4) {
    const h = Math.exp(-u * s), v = c + u * o;
    r.value = r.target + h * (o + v * s), r.velocity = h * (c - u * v * s);
  } else if (g > 0) {
    const h = Math.sqrt(g), v = -u + h, m = -u - h, b = (c - m * o) / (v - m), y = o - b;
    r.value = r.target + b * Math.exp(v * s) + y * Math.exp(m * s), r.velocity = b * v * Math.exp(v * s) + y * m * Math.exp(m * s);
  } else {
    const h = Math.sqrt(-g), v = Math.exp(-u * s), m = Math.cos(h * s), b = Math.sin(h * s);
    r.value = r.target + v * (o * m + (c + u * o) / h * b), r.velocity = v * (c * m - (u * c + r.stiffness * o) / h * b);
  }
}
function km(r) {
  Es = 0, nf = Date.now();
  const s = Math.min(0.1, Math.max(0, (r - Bd) / 1e3));
  Bd = r;
  for (const o of ln)
    My(o, s), Math.abs(o.value - o.target) < 1e-4 && Math.abs(o.velocity) < 1e-3 && (o.value = o.target, o.velocity = 0, ln.delete(o)), o.paint(o.value);
  ln.size && (Es = requestAnimationFrame(km));
}
function zy() {
  return matchMedia("(prefers-reduced-motion: reduce)").matches;
}
function It(r, s, o, c) {
  const u = {
    value: r,
    target: r,
    velocity: 0,
    stiffness: s,
    damping: o,
    paint: c
  };
  return {
    paint: () => c(u.value),
    set(g, h = !1, v) {
      if (u.target = g, v !== void 0 && (u.velocity = v), h || document.hidden || zy()) {
        u.value = g, u.velocity = 0, ln.delete(u), c(g);
        return;
      }
      ln.add(u), nf = Date.now(), Es || (Bd = Number(document.timeline?.currentTime ?? performance.now()), Es = requestAnimationFrame(km));
    },
    tune(g, h) {
      u.stiffness = g, u.damping = h;
    },
    stop: () => {
      ln.delete(u);
    }
  };
}
const Ny = "http://www.w3.org/2000/svg";
let rr;
function Re(r, s) {
  const o = document.createElementNS(Ny, r);
  for (const [c, u] of Object.entries(s)) o.setAttribute(c, String(u));
  return o;
}
function wr() {
  if (rr?.isConnected) return rr;
  const r = Re("svg", {
    width: 0,
    height: 0,
    "aria-hidden": "true"
  });
  return r.style.cssText = "position:absolute;pointer-events:none", rr = Re("defs", {}), r.append(rr), document.body.append(r), rr;
}
const jy = {
  angle: 45,
  glow: 0.4,
  spread: 0.5,
  glowPower: 1.5,
  edge: 0.5,
  edgeWidth: 2,
  edgePower: 1.5
}, Ay = {
  angle: 30,
  glow: 0.4,
  spread: 0.5,
  glowPower: 2,
  edge: 0.5,
  edgeWidth: 1.5,
  edgePower: 1
}, Ft = (r, s, o) => Math.min(o, Math.max(s, r)), Cy = (r) => Math.tanh(1.7724538509 * r);
function Ry(r, s, o, c, u) {
  const g = Math.max(r, s), h = r / g, v = s / g, m = g * (h ** c + v ** c) ** (1 / c), b = h ** (c - 1), y = v ** (c - 1), p = Math.hypot(b, y), w = p / (m / g) ** (c - 1), S = o - m, E = S > 0 ? w + (1 - w) * S / o : w;
  u.distance = -Math.min(o, S / E), u.x = b / p, u.y = y / p;
}
function Os(r, s, o, c, u, g, h) {
  const v = Math.abs(r) - o + u, m = Math.abs(s) - c + u;
  if (v > 0 && m > 0)
    if (g === 2 || u <= 0) {
      const b = Math.hypot(v, m);
      h.distance = b - u, h.x = v / b, h.y = m / b;
    } else Ry(v, m, u, g, h);
  else v > m ? (h.distance = v - u, h.x = 1, h.y = 0) : (h.distance = m - u, h.x = 0, h.y = 1);
}
const F0 = {
  distance: 0,
  x: 0,
  y: 0
};
function wd(r, s, o, c, u, g = 2) {
  if (g !== 2)
    return Os(r, s, o, c, u, g, F0), F0.distance;
  const h = Math.abs(r) - o + u, v = Math.abs(s) - c + u;
  return Math.hypot(Math.max(h, 0), Math.max(v, 0)) + Math.min(Math.max(h, v), 0) - u;
}
function Oy({ width: r, height: s, radius: o, exponent: c = 2 }) {
  let u = "";
  return [
    [
      r - o,
      o,
      1,
      -1
    ],
    [
      r - o,
      s - o,
      1,
      1
    ],
    [
      o,
      s - o,
      -1,
      1
    ],
    [
      o,
      o,
      -1,
      -1
    ]
  ].forEach(([g, h, v, m], b) => {
    for (let y = 0; y <= 32; y++) {
      const p = (b % 2 ? y : 32 - y) / 32 * (Math.PI / 2), [w, S] = [Math.cos(p) ** (2 / c), Math.sin(p) ** (2 / c)];
      u += `${u ? "L" : "M"}${(g + v * o * w).toFixed(2)} ${(h + m * o * S).toFixed(2)}`;
    }
  }), `${u}Z`;
}
function W0(r, s) {
  const o = (s * s + r * r) / (2 * r);
  let c = 0;
  for (let g = 0; g <= 200; g++) {
    const h = g / 200 * s, v = h / Math.sqrt(o * o - h * h);
    c += g === 0 || g === 200 ? v / 2 : v;
  }
  const u = c / 200;
  return {
    radius: o,
    scale: u > 0 ? 0.5 / u : 1
  };
}
const I0 = (r, { radius: s, scale: o }) => {
  const c = Math.min(r, 0.999 * s);
  return c / Math.sqrt(s * s - c * c) * o;
}, ls = (() => {
  const r = /* @__PURE__ */ new Float32Array(256);
  let s = 0;
  for (let o = 0; o < r.length; o++) {
    const c = Math.max(4e-3, o / (r.length - 1)), u = (1 - (1 - c) ** 4) ** 0.25, g = Math.atan((1 - c) ** 3 / u ** 3), h = Math.asin(Math.sin(g) / 1.5);
    r[o] = Math.tan(g - h) * (0.6 + u), s = Math.max(s, r[o]);
  }
  return r.map((o) => o / s);
})();
function Dy(r) {
  const s = Ft(r, 0, 1) * (ls.length - 1), o = Math.floor(s), c = ls[o];
  return c + (ls[Math.min(o + 1, ls.length - 1)] - c) * (s - o);
}
function Ds({ width: r, height: s }, o) {
  const c = o.depth * (o.relative ? Math.min(r, s) : 1);
  return o.maxDepth === void 0 ? c : Math.min(c, o.maxDepth);
}
function Bm(r, s) {
  const o = r.width / 2, c = r.height / 2, u = Ft(r.radius, 0, Math.min(o, c)), g = r.exponent ?? 2, h = Ds(r, s);
  if (s.bezel) {
    const D = Ft(Math.max(u, h), 0, Math.min(o, c));
    return (k, G, R) => {
      if (R.edge = wd(k, G, o, c, u, g), R.x = R.y = R.amount = 0, R.edge >= 0 || h <= 0 || -R.edge >= h) return;
      const H = Math.abs(k) - o + D, A = Math.abs(G) - c + D;
      if (H > 0 && A > 0) {
        const _ = Math.max(H, A), O = g === 2 ? H : (H / _) ** (g - 1), K = g === 2 ? A : (A / _) ** (g - 1), F = Math.hypot(O, K);
        R.x = Math.sign(k) * O / F, R.y = Math.sign(G) * K / F;
      } else H > A ? R.x = Math.sign(k) : R.y = Math.sign(G);
      R.amount = Dy(-R.edge / h);
    };
  }
  const v = s.dome * (s.relative ? Math.min(r.width, r.height) : 1), { splay: m } = s, b = Math.max(0, o - h), y = Math.max(0, c - h), p = Ft(u, 0, Math.min(b, y)), w = h > 0 ? 1 / (h * Math.SQRT2) : 1e6, S = Math.max(0.01, Math.min(v, Math.min(o, c) - 1)), E = v > 0 ? W0(S, o) : null, j = v > 0 ? W0(S, c) : null, N = 0.5 * Math.min(o, c);
  return (D, k, G) => {
    if (G.edge = wd(D, k, o, c, u, g), G.x = G.y = G.amount = 0, G.edge >= 0) return;
    const R = Math.abs(D), H = Math.abs(k);
    let A = E ? Math.sign(D) * I0(R, E) : Ft(D / o, -1, 1), _ = j ? Math.sign(k) * I0(H, j) : Ft(k / c, -1, 1);
    if (m < 1 && N > 0) {
      const O = Math.max(0, 1 - (c - H) / N) * (1 - m), K = Math.max(0, 1 - (o - R) / N) * (1 - m);
      if (O > 1e-3 || K > 1e-3) {
        const F = Math.hypot(A, _);
        A *= 1 - O, _ *= 1 - K;
        const ie = Math.hypot(A, _);
        ie > 1e-3 && (A *= F / ie, _ *= F / ie);
      }
    }
    G.x = A, G.y = _, G.amount = 0.5 * (1 + Cy(wd(D, k, b, y, p, g) * w));
  };
}
const qm = ({ edge: r, amount: s }) => Math.min(1, s * 20, -r);
function Uy(r, s, o, c) {
  const { width: u, height: g } = r, h = u / 2, v = g / 2, m = Math.max(1, Math.round(u * c)), b = Math.max(1, Math.round(g * c)), y = new Uint8ClampedArray(m * b * 4), p = new Uint8ClampedArray(m * b * 4), w = new Uint8ClampedArray(m * b * 4), S = new Uint8ClampedArray(m * b * 4), E = (H, A, _, O = 255) => {
    H[A] = H[A + 1] = H[A + 2] = _, H[A + 3] = O;
  }, j = Bm(r, s), N = {
    edge: 0,
    x: 0,
    y: 0,
    amount: 0
  }, D = Math.cos(o.angle * Math.PI / 180), k = Math.sin(o.angle * Math.PI / 180), G = (1 - o.spread) * Math.SQRT2, R = o.spread * Math.SQRT2;
  for (let H = 0; H < b; H++) for (let A = 0; A < m; A++) {
    const _ = (H * m + A) * 4, O = (A + 0.5) / m * u - h, K = (H + 0.5) / b * g - v;
    j(O, K, N);
    const { edge: F, amount: ie } = N, J = Math.round(255 * Ft(-F, 0, 1));
    if (F >= 0) {
      E(S, _, 0, J), E(y, _, 128), E(p, _, 128), E(w, _, 128, 0);
      continue;
    }
    E(S, _, Math.round(255 * ie), J), E(y, _, Math.round((0.5 - 0.5 * N.x * ie) * 255)), E(p, _, Math.round((0.5 - 0.5 * N.y * ie) * 255));
    const ue = Math.abs(Ft(O / h, -1, 1) * D + Ft(K / v, -1, 1) * k), me = R > 1e-3 ? o.glow * Ft((ue - G) / R, 0, 1) ** o.glowPower * ie : 0, le = o.edge * Math.max(0, 1 + F / o.edgeWidth) * ue ** o.edgePower, I = Math.min(1, me + le);
    E(w, _, Math.round(127 * I + 128), Math.round(255 * qm(N)));
  }
  return {
    columns: m,
    rows: b,
    across: y,
    down: p,
    light: w,
    shape: S
  };
}
function Hy(r, s, o) {
  const { width: c, height: u } = r, g = Math.max(1, Math.round(c * o)), h = Math.max(1, Math.round(u * o)), v = new Float32Array(g * h * 4), m = Bm(r, s), b = {
    edge: 0,
    x: 0,
    y: 0,
    amount: 0
  };
  for (let y = 0; y < h; y++) for (let p = 0; p < g; p++) {
    if (m((p + 0.5) / g * c - c / 2, (y + 0.5) / h * u - u / 2, b), b.edge >= 0) continue;
    const w = (y * g + p) * 4;
    v[w] = b.x * b.amount, v[w + 1] = b.y * b.amount, v[w + 2] = Math.max(0, qm(b)), v[w + 3] = Ft(-b.edge, 0, 1);
  }
  return {
    columns: g,
    rows: h,
    data: v
  };
}
const P0 = /* @__PURE__ */ new Map();
function Ly(r, s) {
  const o = P0.get(r);
  if (o) return o;
  const c = s(), u = document.createElement("canvas");
  u.width = c.columns, u.height = c.rows;
  const g = u.getContext("2d", { willReadFrequently: !0 });
  if (!g) return null;
  const h = g.createImageData(c.columns, c.rows), v = (b) => (h.data.set(b), g.putImageData(h, 0, 0), u.toDataURL()), m = {
    across: v(c.across),
    down: v(c.down),
    light: v(c.light),
    shape: v(c.shape)
  };
  return P0.set(r, m), m;
}
const Us = () => /AppleWebKit\//.test(navigator.userAgent) && !/Chrom(?:e|ium)\//.test(navigator.userAgent), Ts = [
  "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0",
  "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0",
  "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0"
], Pn = (r, s, o) => Re("feColorMatrix", {
  in: r,
  type: "matrix",
  values: s,
  result: o
}), _s = (r, s, o, c, u) => Re("feComposite", {
  in: r,
  in2: s,
  operator: "arithmetic",
  k2: o,
  k3: c,
  result: u
});
function ky(r) {
  return [
    ...Ts.map((s, o) => Pn(`ray-${r}-${o}`, `${s}  0 0 0 0.3333 0`, `light-${r}-${o}`)),
    _s(`light-${r}-0`, `light-${r}-1`, 1, 1, `light-${r}-01`),
    _s(`light-${r}-01`, `light-${r}-2`, 1, 1, `spread-${r}`),
    Pn(`spread-${r}`, "3 0 0 0 0  0 3 0 0 0  0 0 3 0 0  0 0 0 1 0", `bent-${r}`)
  ];
}
function By(r, s) {
  const o = s === "light" ? 1 : 0, c = [], u = (v) => [
    0,
    1,
    2
  ].map((m) => m === v ? `${[
    0,
    1,
    2
  ].map((b) => b === v ? o ? -1 : 1 : 0).join(" ")} 0 ${o}` : "0 0 0 0 0").join("  ") + "  0 0 0 1 0";
  Ts.forEach((v, m) => {
    const b = `ray-${r}-${m}`;
    c.push(Pn(b, "0 0 0 1 0  0 0 0 1 0  0 0 0 1 0  0 0 0 0 1", `cover-${r}-${m}`), Pn(b, "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0", `covers-${r}-${m}`), Pn(b, u(m), `inks-${r}-${m}`));
  }), c.push(Re("feBlend", {
    in: `cover-${r}-0`,
    in2: `cover-${r}-1`,
    mode: "lighten",
    result: `most-${r}-01`
  }), Re("feBlend", {
    in: `most-${r}-01`,
    in2: `cover-${r}-2`,
    mode: "lighten",
    result: `most-${r}`
  }), Pn(`most-${r}`, `0 0 0 0 ${o}  0 0 0 0 ${o}  0 0 0 0 ${o}  1 0 0 0 0`, `inked-${r}`));
  let g = `inked-${r}`;
  Ts.forEach((v, m) => {
    const [b, y] = o ? [`covers-${r}-${m}`, `inks-${r}-${m}`] : [`inks-${r}-${m}`, `covers-${r}-${m}`];
    c.push(_s(g, b, m === 0 ? 0.5 : 1, 0.5, `inked-${r}-${m}a`), _s(`inked-${r}-${m}a`, y, 1, -0.5, `inked-${r}-${m}b`)), g = `inked-${r}-${m}b`;
  });
  const h = Re("feComponentTransfer", {
    in: g,
    result: `bent-${r}`
  });
  return h.append(Re("feFuncA", {
    type: "linear",
    slope: 2,
    intercept: 0
  })), c.push(h), c;
}
function rf(r, s, o) {
  const c = s ? "objectBoundingBox" : "userSpaceOnUse", u = Re("filter", {
    filterUnits: c,
    primitiveUnits: c,
    "color-interpolation-filters": "sRGB"
  });
  if (s) for (const [v, m] of Object.entries({
    x: 0,
    y: 0,
    width: 1,
    height: 1
  })) u.setAttribute(v, String(m));
  const g = r.length === 1, h = r.map(({ maps: v, shine: m, blur: b, ink: y }, p) => {
    const w = (R) => g ? R : `${R}-${p}`, S = (R, H) => Re("feImage", {
      href: R,
      preserveAspectRatio: "none",
      result: H
    }), E = [
      S(v.across, `across-${p}`),
      S(v.down, `down-${p}`),
      S(v.light, w("raw")),
      Re("feFlood", {
        "flood-color": "rgb(128, 128, 128)",
        result: `neutral-${p}`
      })
    ];
    o && E.push(S(v.shape, w("shape"))), u.append(...E);
    for (const R of ["across", "down"]) {
      const H = Re("feComponentTransfer", {
        in: `${R}-grey-${p}`,
        result: `${R}-pull-${p}`
      });
      H.append(Re("feFuncA", {
        type: "linear",
        slope: 0,
        intercept: 0.5
      })), u.append(Re("feComposite", {
        in: `${R}-${p}`,
        in2: `neutral-${p}`,
        operator: "over",
        result: `${R}-grey-${p}`
      }), H);
    }
    const j = Ts.map((R, H) => {
      const A = Re("feDisplacementMap", {
        in: "SourceGraphic",
        in2: `across-pull-${p}`,
        xChannelSelector: "R",
        yChannelSelector: "A",
        result: `across-${p}-${H}`
      }), _ = Re("feDisplacementMap", {
        in: `across-${p}-${H}`,
        in2: `down-pull-${p}`,
        xChannelSelector: "A",
        yChannelSelector: "R",
        result: `ray-${p}-${H}`
      });
      return E.push(A), u.append(A, _), [A, _];
    });
    u.append(...y ? By(p, y) : ky(p));
    let N;
    if (b) {
      N = Re("feGaussianBlur", {
        in: `bent-${p}`,
        result: `soft-${p}`
      });
      const R = S(v.shape, `weight-${p}`);
      E.push(R), u.append(R, Re("feColorMatrix", {
        in: `weight-${p}`,
        type: "matrix",
        values: "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0",
        result: `bends-${p}`
      }), N, Re("feComposite", {
        in: `soft-${p}`,
        in2: `bends-${p}`,
        operator: "in",
        result: `soft-in-${p}`
      }), Re("feComposite", {
        in: `bent-${p}`,
        in2: `bends-${p}`,
        operator: "out",
        result: `sharp-${p}`
      }), Re("feComposite", {
        in: `soft-in-${p}`,
        in2: `sharp-${p}`,
        operator: "arithmetic",
        k2: 1,
        k3: 1,
        result: `softened-${p}`
      }));
    }
    const D = b ? `softened-${p}` : `bent-${p}`;
    let k = D, G;
    if (m > 0) {
      const R = `0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 1 0 ${-0.5019607843137255}`, H = Re("feComposite", {
        in: `glint-${p}`,
        in2: D,
        operator: "arithmetic",
        k2: m,
        k3: 1,
        result: `lit-${p}`
      });
      u.append(Re("feColorMatrix", {
        in: w("raw"),
        type: "matrix",
        values: R,
        result: `glint-${p}`
      }), H), G = (A) => H.setAttribute("k2", String(m * A)), k = `lit-${p}`;
    } else if (m < 0) {
      const R = (A) => {
        const _ = `0 0 ${A} 0 ${1 - 128 * A / 255}`;
        return `${_}  ${_}  ${_}  0 0 0 0 1`;
      }, H = Re("feColorMatrix", {
        in: w("raw"),
        type: "matrix",
        values: R(m),
        result: `shade-${p}`
      });
      u.append(H, Re("feComposite", {
        in: `shade-${p}`,
        in2: D,
        operator: "arithmetic",
        k1: 1,
        result: `lit-${p}`
      })), G = (A) => H.setAttribute("values", R(m * A)), k = `lit-${p}`;
    }
    return u.append(Re("feComposite", {
      in: k,
      in2: w("raw"),
      operator: "in",
      result: w("inside")
    })), {
      boxed: E,
      rays: j,
      soften: N,
      light: G
    };
  });
  if (!g) for (const v of [
    "raw",
    "inside",
    ...o ? ["shape"] : []
  ]) {
    const m = Re("feMerge", { result: v });
    r.forEach((b, y) => m.append(Re("feMergeNode", { in: `${v}-${y}` }))), u.append(m);
  }
  return u.append(Re("feComposite", {
    in: "SourceGraphic",
    in2: "raw",
    operator: "out",
    result: "outside"
  }), Re("feComposite", {
    in: "inside",
    in2: "outside",
    operator: "arithmetic",
    k2: 1,
    k3: 1,
    result: "seen"
  })), o && u.append(Re("feComposite", {
    in: "seen",
    in2: "shape",
    operator: "in"
  })), {
    filter: u,
    parts: h
  };
}
function of(r, s, o, c, u) {
  if (!u) for (const [g, h] of Object.entries({
    x: 0,
    y: 0,
    width: o,
    height: c
  })) r.filter.setAttribute(g, String(h));
  s.forEach((g, h) => {
    const v = r.parts[h], m = [
      1 + 0.2 * g.dispersion,
      1 + 0.1 * g.dispersion,
      1
    ];
    v.rays.forEach(([p, w], S) => {
      p.setAttribute("scale", String((u ? g.reach / o : g.reach) * m[S])), w.setAttribute("scale", String((u ? g.reach / c : g.reach) * m[S]));
    });
    const b = Math.max(g.blur, 0.01);
    v.soften?.setAttribute("stdDeviation", u ? `${b / o} ${b / c}` : String(b)), v.light?.(g.light ?? 1);
    const y = u ? {
      x: g.x / o,
      y: g.y / c,
      width: g.width / o,
      height: g.height / c
    } : {
      x: g.x,
      y: g.y,
      width: g.width,
      height: g.height
    };
    for (const p of v.boxed) for (const [w, S] of Object.entries(y)) p.setAttribute(w, String(S));
  });
}
const qy = /* @__PURE__ */ new Map([
  ["round", 1],
  ["squircle", 2],
  ["square", 1 / 0],
  ["bevel", 0],
  ["scoop", -1],
  ["notch", -1 / 0]
]);
function Gy(r) {
  const s = r.getPropertyValue("corner-top-left-shape").trim(), o = qy.get(s);
  if (o !== void 0) return o;
  const c = /^superellipse\(\s*(.+?)\s*\)$/.exec(s)?.[1];
  if (!c) return 1;
  if (c.endsWith("infinity")) return c.startsWith("-") ? -1 / 0 : 1 / 0;
  const u = parseFloat(c);
  return Number.isFinite(u) ? u : 1;
}
const Yy = 10;
function nn(r, s = getComputedStyle(r)) {
  const o = r.offsetWidth, c = r.offsetHeight;
  if (!o || !c) return null;
  const u = s.borderTopLeftRadius, g = Gy(s), h = g >= Yy ? 0 : Math.min(o / 2, c / 2, u.endsWith("%") ? Math.min(o, c) * parseFloat(u) / 100 : parseFloat(u) || 0);
  return g > 1 && h > 0 ? {
    width: o,
    height: c,
    radius: h,
    exponent: 2 ** g
  } : {
    width: o,
    height: c,
    radius: h
  };
}
const qd = "data-glisse-refraction", jl = (r) => r.closest(`[${qd}]`)?.getAttribute(qd) === "off";
function sf(r, s, o) {
  const c = parseFloat(r.getPropertyValue("--lg-lens-shine")) || 0, u = o.strengthProperty ? parseFloat(r.getPropertyValue(o.strengthProperty)) : NaN, g = c > 0 ? o.darkStrength ?? o.strength : o.strength, h = Number.isFinite(u) ? u : g, v = o.dispersionProperty ? parseFloat(r.getPropertyValue(o.dispersionProperty)) : NaN, m = Number.isFinite(v) ? Math.max(0, v) : o.dispersion;
  return {
    reach: h * (o.bezel ? Ds(s, o) : Math.min(s.width, s.height)),
    dispersion: m,
    page: c
  };
}
function cf(r, s, o = r) {
  const c = getComputedStyle(r), u = o === r ? nn(r, c) : nn(o);
  if (!u) return null;
  const { width: g, height: h, radius: v } = u, { reach: m, dispersion: b, page: y } = sf(c, u, s), p = !jl(r), w = p ? m : 0, S = s.paintsLight ? 0 : s.shine === void 0 ? y : Math.sign(y) * s.shine, E = Math.min(devicePixelRatio || 1, 2), j = y < 0 && !s.paintsLight ? Ay : jy, N = s.edgeWidth === void 0 ? j : {
    ...j,
    edgeWidth: s.edgeWidth
  }, D = [
    g,
    h,
    v,
    u.exponent ?? 2,
    E,
    JSON.stringify(N),
    JSON.stringify(s)
  ].join("|"), k = Ly(D, () => Uy(u, s, N, E)), G = p ? s.blur ?? 0 : 0, R = s.ink ? y < 0 ? "light" : "dark" : void 0;
  return k ? {
    maps: k,
    key: `${D}|${S}|${R}`,
    shine: S,
    ink: R,
    blur: G,
    reach: w,
    dispersion: b,
    width: g,
    height: h
  } : null;
}
const Sd = /* @__PURE__ */ new Map();
let Gm = 0;
function Ed(r) {
  const { content: s } = r, o = s.getBoundingClientRect(), c = s.offsetWidth ?? (s.clientWidth || o.width), u = s.offsetHeight ?? (s.clientHeight || o.height), g = [];
  if (c && u) {
    const p = o.width / c || 1;
    for (const w of r.members) {
      const S = w.glass.getBoundingClientRect();
      if (!w.fit || !S.width || !S.height) continue;
      const E = S.width / p, j = S.height / p, N = w.fit.reach * (Math.min(E, j) / Math.min(w.fit.width, w.fit.height)) * w.amount, { dispersion: D } = w.fit, k = w.fit.blur * w.amount, G = w.options.lightLifts ? w.amount : 1;
      w.placed = {
        x: (S.left - o.left) / p,
        y: (S.top - o.top) / p,
        width: E,
        height: j,
        reach: N,
        dispersion: D,
        blur: k,
        light: G
      }, g.push(w);
    }
  }
  if (!g.length) {
    r.placed = "", s.style.removeProperty("filter"), r.standIn && s.style.removeProperty("visibility"), r.standIn = !1;
    return;
  }
  const h = Us(), v = g.some((p) => p.replaces);
  r.standIn = v;
  const m = g.map((p) => p.fit.key).join(`
`) + (v ? `
stand-in` : "");
  (m !== r.built || !r.graph) && (r.graph?.filter.remove(), r.graph = rf(g.map((p) => p.fit), h, v), wr().append(r.graph.filter), r.built = m, r.placed = "");
  const b = g.map((p) => p.placed), y = [
    c,
    u,
    ...b.flatMap(({ x: p, y: w, width: S, height: E, reach: j, dispersion: N, blur: D, light: k = 1 }) => [
      p,
      w,
      S,
      E,
      j,
      N,
      D,
      k
    ])
  ].map((p) => p.toFixed(2)).join(" ");
  if (y !== r.placed) {
    r.placed = y, of(r.graph, b, c, u, h), r.graph.filter.id = `${r.name}-${++r.version}`, s.style.filter = `url("#${r.graph.filter.id}")`;
    for (const p of g) {
      if (!p.replaces) continue;
      s.style.visibility = "visible";
      const { x: w, y: S, width: E, height: j } = p.placed, N = p.replaces.getBoundingClientRect(), D = o.width / c || 1;
      pr(p.replaces, {
        image: `url("${p.fit.maps.shape}"), linear-gradient(#000, #000)`,
        position: `${w + (o.left - N.left) / D}px ${S + (o.top - N.top) / D}px, 0 0`,
        size: `${E}px ${j}px, 100% 100%`
      });
    }
  }
}
function yr(r) {
  if ("requestIdleCallback" in window) {
    const o = requestIdleCallback(r, { timeout: 500 });
    return () => cancelIdleCallback(o);
  }
  const s = setTimeout(r, 50);
  return () => clearTimeout(s);
}
let Ym = -1 / 0, fr = !1, em = !1;
const Gd = /* @__PURE__ */ new Set(), ms = /* @__PURE__ */ new Set(), tm = () => {
  Ym = Date.now();
}, Xm = () => {
  if (em) return;
  em = !0;
  const r = {
    capture: !0,
    passive: !0
  };
  for (const o of [
    "pointerdown",
    "pointerup",
    "keydown"
  ]) window.addEventListener(o, tm, r);
  window.addEventListener("pointerdown", () => {
    fr = !0;
    for (const o of [...Gd]) o();
  }, r);
  const s = () => {
    if (fr) {
      fr = !1;
      for (const o of [...ms]) o();
    }
  };
  for (const o of [
    "pointerup",
    "pointercancel",
    "blur"
  ]) window.addEventListener(o, s, r);
  window.addEventListener("pointermove", (o) => {
    o.buttons ? (fr = !0, tm()) : s();
  }, r);
};
function Xy(r) {
  return Xm(), Gd.add(r), () => {
    Gd.delete(r);
  };
}
const $y = 600, Vy = 4e3;
function Qy(r) {
  Xm();
  let s = Date.now(), o = () => {
  }, c = 0;
  const u = () => {
    if (fr) {
      const g = () => {
        ms.delete(g), s = Date.now(), u();
      };
      ms.add(g), o = () => {
        ms.delete(g);
      };
      return;
    }
    if ((kd(Ym, $y) || _y()) && kd(s, Vy)) {
      c = window.setTimeout(u, 100);
      return;
    }
    o = yr(r);
  };
  return u(), () => {
    clearTimeout(c), o();
  };
}
function Zy(r) {
  let s = () => {
  };
  const o = () => {
    document.hidden || (document.removeEventListener("visibilitychange", o), s = yr(r));
  };
  return document.addEventListener("visibilitychange", o), o(), () => {
    document.removeEventListener("visibilitychange", o), s();
  };
}
const si = () => document.hidden || matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more), (prefers-reduced-motion: reduce)").matches, rn = (r) => !r.getClientRects().length, Ky = (r) => {
  const s = getComputedStyle(r), o = (c) => parseFloat(s[`border${c}Width`]) || 0;
  return `position:absolute;inset:${-o("Top")}px auto auto ${-o("Left")}px;box-sizing:border-box;width:calc(100% + ${o("Left") + o("Right")}px);height:calc(100% + ${o("Top") + o("Bottom")}px);margin:0;opacity:0.01;pointer-events:none`;
}, Jy = [
  "data-testid",
  "data-test-id",
  "data-test",
  "data-cy",
  "data-qa"
];
function uf(r) {
  const s = r.cloneNode(!0);
  for (const o of [s, ...s.querySelectorAll("*")]) for (const c of [
    "id",
    "role",
    "name",
    ...Jy
  ]) o.removeAttribute(c);
  return s.inert = !0, s.setAttribute("aria-hidden", "true"), s.style.cssText += `;${Ky(r)}`, r.append(s), s;
}
function Fy(r, s) {
  let o = 0;
  const c = Zy(() => {
    if (s() || si()) return;
    o = 4, r(0.02);
    const u = () => {
      if (o) {
        if (--o) return void requestAnimationFrame(u);
        s() || r(0);
      }
    };
    requestAnimationFrame(u);
  });
  return () => {
    c(), o = 0;
  };
}
const lm = [
  "image",
  "position",
  "size",
  "repeat",
  "composite"
];
function pr(r, s) {
  for (const c of lm)
    r.style.removeProperty(`-webkit-mask-${c}`), r.style.removeProperty(`mask-${c}`);
  if (!s) return;
  const o = {
    ...s,
    repeat: "no-repeat",
    composite: "exclude"
  };
  for (const c of lm)
    r.style.setProperty(`-webkit-mask-${c}`, c === "composite" ? "xor" : o[c]), r.style.setProperty(`mask-${c}`, o[c]);
}
function Hs(r, s, o, c) {
  let u = Sd.get(s);
  u || (u = {
    content: s,
    lenses: 0,
    members: [],
    name: `glisse-lens-${Gm++}`,
    standIn: !1,
    built: "",
    placed: "",
    version: 0
  }, Sd.set(s, u));
  const g = u;
  g.lenses++;
  const h = {
    glass: r,
    options: o,
    replaces: c,
    amount: 1
  };
  let v = !1;
  const m = () => {
    h.fit = cf(r, o) ?? void 0;
  }, b = {
    setActive(y) {
      y !== v && (v = y, v ? (g.members.push(h), m()) : (g.members.splice(g.members.indexOf(h), 1), c && pr(c)), Ed(g));
    },
    update(y) {
      y !== void 0 && (h.amount = Ft(y, 0, 1)), v && Ed(g);
    },
    refit() {
      v && (m(), Ed(g));
    },
    destroy() {
      b.setActive(!1), !(--g.lenses > 0) && (g.graph?.filter.remove(), Sd.delete(s));
    }
  };
  return b;
}
function Wy(r, s) {
  const o = `glisse-bend-${Gm++}`;
  let c = null, u = null, g = "", h = 0, v = 0;
  const m = () => {
    if (!c || !u) return;
    const { width: b, height: y, dispersion: p, blur: w } = c, S = c.reach * h;
    of(u, [{
      x: 0,
      y: 0,
      width: b,
      height: y,
      reach: S,
      dispersion: p,
      blur: w * h
    }], b, y, !1), u.filter.id = `${o}-${++v}`, r.style.setProperty("--lg-filter", `url("#${u.filter.id}")`);
  };
  return {
    update(b) {
      b = Math.round(Ft(b, 0, 1) * 20) / 20, b !== h && (h = b, m());
    },
    refit() {
      c = cf(r, s), c && (c.key !== g && (u?.filter.remove(), u = rf([{
        maps: c.maps,
        shine: 0,
        blur: c.blur
      }], !1, !1), wr().append(u.filter), g = c.key), m());
    },
    destroy() {
      u?.filter.remove(), u = null, r.style.removeProperty("--lg-filter");
    }
  };
}
const Td = /* @__PURE__ */ new Map();
function Iy(r, s, o = r) {
  const c = cf(r, s, o);
  if (!c) return;
  const { maps: u, key: g, shine: h, reach: v, dispersion: m, width: b, height: y } = c, p = `${g}|${v}|${m}`;
  let w = Td.get(p);
  if (!w) {
    const S = rf([{
      maps: u,
      shine: h
    }], !1, !1);
    of(S, [{
      x: 0,
      y: 0,
      width: b,
      height: y,
      reach: v,
      dispersion: m,
      blur: 0
    }], b, y, !1), w = `glisse-backdrop-${Td.size}`, S.filter.id = w, wr().append(S.filter), Td.set(p, w);
  }
  r.style.setProperty("--lg-filter", `url("#${w}") var(--lg-finish, saturate(1.5))`);
}
const Py = /^(IMG|VIDEO|CANVAS)$/, e1 = `#version 300 es
out vec2 st;
void main() {
  vec2 corner = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  st = vec2(corner.x + 1.0, 1.0 - corner.y) * 0.5;
  gl_Position = vec4(corner, 0.0, 1.0);
}`, t1 = `#version 300 es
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
}`, l1 = [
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
let Ta, _d = 0, am = 0;
function _a() {
  if (Ta !== void 0) return Ta;
  if (Ta = null, typeof document > "u") return null;
  try {
    Ta = a1();
  } catch {
  }
  return Ta;
}
function a1() {
  const r = document.createElement("canvas"), s = r.getContext?.("webgl2", {
    antialias: !1,
    depth: !1,
    stencil: !1,
    premultipliedAlpha: !0
  }), o = document.createElement("canvas").getContext?.("2d", { willReadFrequently: !0 });
  if (!s || !o) return null;
  const c = s.createProgram();
  for (const [g, h] of [[s.VERTEX_SHADER, e1], [s.FRAGMENT_SHADER, t1]]) {
    const v = s.createShader(g);
    s.shaderSource(v, h), s.compileShader(v), s.attachShader(c, v);
  }
  if (s.linkProgram(c), !s.getProgramParameter(c, s.LINK_STATUS)) return null;
  s.useProgram(c), s.uniform1i(s.getUniformLocation(c, "under"), 0), s.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !0), s.enable(s.SCISSOR_TEST), r.addEventListener("webglcontextlost", () => {
    document.visibilityState !== "hidden" && (_d = performance.now() - am > 1e4 ? 1 : _d + 1), Ta = _d > 3 ? null : void 0;
    for (const g of gr.values()) g.texture = null;
  }, { once: !0 }), am = performance.now();
  const u = s.createTexture();
  return s.bindTexture(s.TEXTURE_2D, u), s.texParameteri(s.TEXTURE_2D, s.TEXTURE_MIN_FILTER, s.LINEAR), s.texImage2D(s.TEXTURE_2D, 0, s.RGBA, 1, 1, 0, s.RGBA, s.UNSIGNED_BYTE, /* @__PURE__ */ new Uint8Array(4)), s.viewport(0, 0, 1, 1), s.scissor(0, 0, 1, 1), s.drawArrays(s.TRIANGLES, 0, 3), o.drawImage(r, 0, 0), s.deleteTexture(u), {
    canvas: r,
    gl: s,
    at: Object.fromEntries(l1.map((g) => [g, s.getUniformLocation(c, g)])),
    largest: Math.min(Number(s.getParameter(s.MAX_TEXTURE_SIZE)) || 4096, 8192),
    pen: o
  };
}
const n1 = 3e4, gr = /* @__PURE__ */ new Map();
function $m(r) {
  const [s, o] = r instanceof HTMLImageElement ? [r.naturalWidth, r.naturalHeight] : r instanceof HTMLVideoElement ? [r.videoWidth, r.videoHeight] : [r.width, r.height];
  return !s || !o || r instanceof HTMLImageElement && !r.complete || r instanceof HTMLVideoElement && r.readyState < 2 ? null : [s, o];
}
const i1 = ({ media: r, shot: s }, o) => r instanceof HTMLImageElement ? r1(r) : r instanceof HTMLVideoElement ? s ?? r.currentTime : o, nm = /* @__PURE__ */ new WeakMap();
function r1(r) {
  const s = r.currentSrc || r.src;
  if (typeof r.decode != "function") return s;
  let o = nm.get(r);
  if (o?.of !== s) {
    const c = {
      of: s,
      done: !1
    };
    nm.set(r, o = c);
    const u = () => {
      c.done = !0;
    };
    r.decode().then(u, u);
  }
  return o.done ? s : `${s} `;
}
function o1(r) {
  const s = r.media;
  if (s instanceof HTMLCanvasElement) return;
  const o = () => {
    if (!r.barred) return;
    r.barred = !1;
    const g = [...r.again];
    r.again.clear();
    for (const h of g) h();
  }, c = s instanceof HTMLVideoElement ? "loadeddata" : "load";
  if (s.addEventListener(c, o), r.unwatch = () => s.removeEventListener(c, o), !(s instanceof HTMLVideoElement) || !s.requestVideoFrameCallback) return;
  r.shot = 0;
  const u = () => {
    r.held && (r.shot++, s.requestVideoFrameCallback(u));
  };
  s.requestVideoFrameCallback(u);
}
function im(r, s, o) {
  if (s.barred) return !1;
  if (s.frame === o) return !!s.texture;
  s.frame = o;
  const { media: c } = s;
  if (!c.isConnected) return !!s.texture;
  c instanceof HTMLCanvasElement && (Yd = !0);
  const u = $m(c);
  if (!u) return !!s.texture;
  const g = i1(s, o);
  if (s.texture && g === s.shows) return !0;
  const { gl: h } = r;
  s.texture ? h.bindTexture(h.TEXTURE_2D, s.texture) : (s.texture = h.createTexture(), h.bindTexture(h.TEXTURE_2D, s.texture), h.texParameteri(h.TEXTURE_2D, h.TEXTURE_MIN_FILTER, h.LINEAR_MIPMAP_LINEAR), h.texParameteri(h.TEXTURE_2D, h.TEXTURE_MAG_FILTER, h.LINEAR), h.texParameteri(h.TEXTURE_2D, h.TEXTURE_WRAP_S, h.CLAMP_TO_EDGE), h.texParameteri(h.TEXTURE_2D, h.TEXTURE_WRAP_T, h.CLAMP_TO_EDGE));
  try {
    const v = Math.min(1, r.largest / u[0], r.largest / u[1]);
    if (v < 1) {
      const m = r.pen.canvas;
      m.width = Math.floor(u[0] * v), m.height = Math.floor(u[1] * v), r.pen.drawImage(c, 0, 0, m.width, m.height), h.texImage2D(h.TEXTURE_2D, 0, h.RGBA, h.RGBA, h.UNSIGNED_BYTE, m), [s.width, s.height] = [m.width, m.height];
    } else
      h.texImage2D(h.TEXTURE_2D, 0, h.RGBA, h.RGBA, h.UNSIGNED_BYTE, c), [s.width, s.height] = u;
  } catch {
    s.barred = !0, h.deleteTexture(s.texture), s.texture = null;
    for (const v of s.lenses) v.bar();
    return !1;
  }
  return h.generateMipmap(h.TEXTURE_2D), s.shows = g, s.version++, !0;
}
function rm(r, s) {
  const [, o, c] = new RegExp(`${s}\\(\\s*([\\d.]+)(%?)\\s*\\)`).exec(r) ?? [];
  return o ? parseFloat(o) / (c ? 100 : 1) : 1;
}
function Vm(r) {
  const s = r.getPropertyValue("--lg-filter");
  if (s.trim()) return {
    gain: rm(s, "brightness"),
    saturation: rm(s, "saturate")
  };
  const o = parseFloat(r.getPropertyValue("--lg-gain")), c = parseFloat(r.getPropertyValue("--lg-saturate"));
  return {
    gain: Number.isFinite(o) ? o : 1,
    saturation: Number.isFinite(c) ? c : 1.5
  };
}
function s1(r, s, o) {
  const c = r.getBoundingClientRect(), u = o.objectFit;
  if (u === "fill" || !u) return c;
  const g = c.width / s[0], h = c.height / s[1];
  let v = u === "cover" ? Math.max(g, h) : u === "contain" ? Math.min(g, h) : 1;
  if (u === "none" || u === "scale-down") {
    const S = r.offsetWidth ? c.width / r.offsetWidth : 1;
    v = u === "none" ? S : Math.min(S, g, h);
  }
  const m = s[0] * v, b = s[1] * v, [y = "50%", p = "50%"] = o.objectPosition.split(" "), w = (S, E, j) => S.endsWith("%") ? E * parseFloat(S) / 100 : (parseFloat(S) || 0) * j;
  return new DOMRect(c.x + w(y, c.width - m, r.offsetWidth ? c.width / r.offsetWidth : 1), c.y + w(p, c.height - b, r.offsetHeight ? c.height / r.offsetHeight : 1), m, b);
}
const za = /* @__PURE__ */ new Set();
let an = 0, Ms = 0, Yd = !1;
const om = -1;
let as;
function c1() {
  as || (as = new MessageChannel(), as.port1.onmessage = () => {
    an === om && (an = za.size ? requestAnimationFrame(df) : 0);
  }), an = om, as.port2.postMessage(0);
}
function df() {
  Ms++, Yd = !1;
  const r = _a();
  if (r) for (const s of za) s.draw(r, Ms);
  else {
    for (const s of [...za]) s.bar(!0);
    za.clear();
  }
  za.size ? Yd && typeof MessageChannel < "u" ? c1() : an = requestAnimationFrame(df) : an = 0;
}
const ns = /* @__PURE__ */ new Map();
let Md;
function sm(r) {
  let s = ns.get(r);
  if (s) return s;
  if (Md === void 0) {
    const v = document.createElement("canvas");
    v.width = v.height = 1, Md = v.getContext("2d", { willReadFrequently: !0 });
  }
  const o = Md;
  if (!o) return [
    0,
    0,
    0,
    0
  ];
  o.clearRect(0, 0, 1, 1), o.fillStyle = "#0000", o.fillStyle = r, o.fillRect(0, 0, 1, 1);
  const [c = 0, u = 0, g = 0, h = 0] = o.getImageData(0, 0, 1, 1).data;
  return s = [
    c / 255,
    u / 255,
    g / 255,
    h / 255
  ], ns.size > 64 && ns.clear(), ns.set(r, s), s;
}
const u1 = (r) => Py.test(r.tagName) && !!_a(), d1 = () => !!_a();
function f1(r, s, o) {
  const c = parseFloat(r.getPropertyValue("--lg-glass-depth"));
  return Number.isFinite(c) ? Math.max(0, Math.min(1, c)) * Math.min(s.width, s.height) / 2 : Ds(s, o);
}
const g1 = (r) => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 ${r.width} ${r.height}' preserveAspectRatio='none'>${r.exponent ? `<path d='${Oy(r)}'/>` : `<rect width='${r.width}' height='${r.height}' rx='${r.radius}'/>`}</svg>`)}")`;
function Qm(r, s, o, c = {}) {
  const { layers: u, replaces: g, tune: h, instead: v } = c;
  let m = null;
  const b = document.createElement("i");
  b.className = "lg-drawn", b.setAttribute("aria-hidden", "true");
  const y = document.createElement("canvas"), p = y.getContext("2d");
  b.append(y);
  let w = s ? gr.get(s) : void 0;
  s && !w && (w = {
    media: s,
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
  }, gr.set(s, w)), w && !w.held++ && (clearTimeout(w.spare), w.unwatch?.(), o1(w));
  const S = w ?? null, E = yr(() => {
    if (R || matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)").matches) return;
    const M = _a();
    M && S && !S.texture && s instanceof HTMLImageElement && im(M, S, Ms);
  }), j = /* @__PURE__ */ new Float32Array(16), N = /* @__PURE__ */ new Float32Array(4), D = /* @__PURE__ */ new Float32Array(4), k = /* @__PURE__ */ new Float32Array(16);
  let G = !1, R = !1, H = null, A = 0, _ = 0, O = 0, K = 0, F = 1.5, ie = 1, J = 1, ue = "", me = "", le = "", I = "", Y = null, re = null;
  const V = () => {
    if (Y = getComputedStyle(r), re = s ? getComputedStyle(s) : null, H = nn(r, Y), !H) return;
    if (h) {
      A = h.depth * Math.min(H.width, H.height) / 2;
      const W = !jl(r);
      _ = W ? h.bend * A : 0, { dispersion: O, blur: K } = h, F = h.saturate ?? 1.5, ie = 1, J = W ? h.zoom ?? 1 : 1;
    } else {
      A = f1(Y, H, o);
      const W = sf(Y, H, o);
      _ = W.reach / Math.max(Ds(H, o), 1e-3) * A * 0.5, O = W.dispersion;
      const ne = parseFloat(Y.getPropertyValue("--lg-blur"));
      K = Number.isFinite(ne) ? ne : 3, { gain: ie, saturation: F } = Vm(Y);
      const oe = parseFloat(Y.getPropertyValue("--lg-glass-zoom"));
      J = Number.isFinite(oe) ? Math.max(0.25, Math.min(8, oe)) : 1;
    }
    le = g ? g1(H) : "";
    const M = [
      H.width,
      H.height,
      H.radius,
      H.exponent ?? 2,
      A,
      _,
      O,
      K,
      F,
      ie,
      J
    ].join("|");
    M !== me && (me = M, ue = "", I = "");
  }, ge = (M) => {
    M ? b.parentNode !== r && r.prepend(b) : (b.remove(), r.removeAttribute("data-drawn"));
  }, Te = () => {
    R || !m || (m.setActive(!1), m.destroy(), m = null, G && (G = !1, He.setActive(!0)));
  }, xe = {
    bar(M) {
      u && !M || (ge(!1), g && pr(g), I = "", S?.lenses.delete(xe), za.delete(xe), !(m || !v) && (m = v(), M || S?.again.add(Te), G && m.setActive(!0)));
    },
    draw(M, W) {
      if (!p || !H || !Y || (r.offsetWidth !== H.width || r.offsetHeight !== H.height) && (V(), !H))
        return;
      const ne = r.getBoundingClientRect();
      if (!ne.width || !ne.height || ne.bottom < 0 || ne.right < 0 || ne.top > innerHeight || ne.left > innerWidth || b.checkVisibility?.() === !1) return;
      const oe = Math.min(devicePixelRatio || 1, 2);
      let he = ne;
      const Z = S && !(S.barred && u) ? S : null;
      if (Z && s && re) {
        if (!im(M, Z, W)) return;
        const ze = $m(s);
        if (!ze || (he = s1(s, ze, re), !he.width || !he.height)) return;
      }
      if (b.parentNode !== r && ge(!0), g && !Z) {
        const ze = g.getBoundingClientRect(), Ce = g.offsetWidth ? ze.width / g.offsetWidth : 1, nt = `${((ne.x - ze.x) / Ce).toFixed(2)}px ${((ne.y - ze.y) / Ce).toFixed(2)}px, 0 0`, ot = `${(ne.width / Ce).toFixed(2)}px ${(ne.height / Ce).toFixed(2)}px, 100% 100%`;
        nt + ot !== I && (I = nt + ot, pr(g, {
          image: `${le}, linear-gradient(#000, #000)`,
          position: nt,
          size: ot
        }));
      }
      let se = 0;
      for (const ze of u?.() ?? []) {
        if (se === 4) break;
        const Ce = ze.getBoundingClientRect();
        if (!Ce.width || !Ce.height) continue;
        const nt = getComputedStyle(ze), [ot, Lt, Cl, Jl] = sm(nt.backgroundColor), ml = Jl * (parseFloat(nt.opacity) || 0);
        if (ml <= 0) continue;
        const kt = ze.offsetWidth ? Ce.width / ze.offsetWidth : 1;
        j.set([
          (Ce.x + Ce.width / 2 - ne.x) * oe,
          (Ce.y + Ce.height / 2 - ne.y) * oe,
          Ce.width / 2 * oe,
          Ce.height / 2 * oe
        ], se * 4);
        const Rl = nn(ze, nt);
        N[se] = (Rl?.radius ?? 0) * kt * oe, D[se] = Rl?.exponent ?? 2, k.set([
          ot,
          Lt,
          Cl,
          ml
        ], se * 4), se++;
      }
      const P = Y.backgroundColor, ce = [
        (ne.x - he.x).toFixed(2),
        (ne.y - he.y).toFixed(2),
        ne.width.toFixed(2),
        ne.height.toFixed(2),
        he.width.toFixed(2),
        he.height.toFixed(2),
        oe,
        A,
        _,
        O,
        K,
        P,
        Z?.version,
        se,
        se ? j.subarray(0, se * 4).join() + N.subarray(0, se).join() + D.subarray(0, se).join() + k.subarray(0, se * 4).join() : ""
      ].join("|");
      if (ce === ue) return;
      ue = ce;
      const Se = Math.round(ne.width * oe), C = Math.round(ne.height * oe), { gl: ee, at: de } = M, Ne = (ze) => Math.ceil(ze * 1.25 / 64) * 64;
      M.canvas.width < Se && (M.canvas.width = Ne(Se)), M.canvas.height < C && (M.canvas.height = Ne(C));
      const Me = Math.min(ne.width, ne.height) / Math.min(H.width, H.height) * oe, at = Math.min(Math.max(H.radius, A), Math.min(H.width, H.height) / 2);
      ee.viewport(0, 0, Se, C), ee.scissor(0, 0, Se, C), ee.clearColor(0, 0, 0, 0), ee.clear(ee.COLOR_BUFFER_BIT), ee.activeTexture(ee.TEXTURE0), ee.bindTexture(ee.TEXTURE_2D, Z?.texture ?? null), ee.uniform1f(de.backed, Z ? 1 : 0), ee.uniform1i(de.count, se), se && (ee.uniform4fv(de.boxes, j), ee.uniform1fv(de.rounds, N), ee.uniform1fv(de.curves, D), ee.uniform4fv(de.paints, k)), ee.uniform2f(de.size, Se, C), ee.uniform1f(de.radius, H.radius * Me), ee.uniform1f(de.curve, H.exponent ?? 2), ee.uniform1f(de.turn, at * Me), ee.uniform1f(de.depth, A * Me), ee.uniform1f(de.bend, _ * Me), ee.uniform1f(de.split, 0.2 * O), ee.uniform1f(de.zoom, J), ee.uniform2f(de.origin, (ne.x - he.x) * oe, (ne.y - he.y) * oe), ee.uniform2f(de.span, he.width * oe, he.height * oe);
      const vt = S ? Math.max(S.width / (he.width * oe), S.height / (he.height * oe)) : 1;
      ee.uniform1f(de.finest, Math.log2(Math.max(vt, 1e-3))), ee.uniform1f(de.soft, Math.log2(Math.max(1, 2.5 * K * Me))), ee.uniform1f(de.saturation, F), ee.uniform1f(de.gain, ie), ee.uniform3f(de.light, 1.5 * oe, h?.rim ?? 0, Math.max(1.5 * oe, 0.07 * Math.min(Se, C))), ee.uniform4f(de.tint, ...sm(P)), ee.drawArrays(ee.TRIANGLES, 0, 3), y.width !== Se || y.height !== C ? (y.width = Se, y.height = C) : p.clearRect(0, 0, Se, C), p.drawImage(M.canvas, 0, M.canvas.height - C, Se, C, 0, 0, Se, C), r.hasAttribute("data-drawn") || r.setAttribute("data-drawn", "whole");
    }
  }, He = {
    setActive(M) {
      if (M !== G) {
        if (G = M, v && !m && (u ? !_a() : S?.barred) && (m = v(), _a() && S?.again.add(Te)), m) return m.setActive(M);
        if (G) {
          if (S?.barred && !u || !_a()) return;
          V(), ge(!0), S?.lenses.add(xe), za.add(xe), xe.draw(_a(), Ms), an || (an = requestAnimationFrame(df));
        } else
          ge(!1), g && pr(g), I = "", S?.lenses.delete(xe), za.delete(xe);
      }
    },
    update(M) {
      m?.update(M);
    },
    refit() {
      m ? m.refit() : G && V();
    },
    destroy() {
      R || (R = !0, E(), He.setActive(!1), m?.destroy(), S?.again.delete(Te), !(!S || !s || --S.held > 0) && (S.spare = setTimeout(() => {
        S.held || (S.unwatch?.(), S.texture && Ta && Ta.gl.deleteTexture(S.texture), S.texture = null, gr.get(s) === S && gr.delete(s));
      }, n1)));
    }
  };
  return He;
}
const cm = () => Us() && !!Zm(), h1 = (r, s, o) => Math.min(o, Math.max(s, r)), p1 = `#version 300 es
out vec2 uv;
out vec2 st;
void main() {
  vec2 corner = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  uv = vec2(corner.x + 1.0, 1.0 - corner.y) * 0.5;
  st = (corner + 1.0) * 0.5;
  gl_Position = vec4(corner, 0.0, 1.0);
}`, m1 = `#version 300 es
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
}`, v1 = `#version 300 es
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
}`, b1 = `#version 300 es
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
let Ma;
function Zm() {
  if (Ma !== void 0) return Ma;
  if (Ma = null, typeof document > "u") return null;
  try {
    Ma = x1();
  } catch {
  }
  return Ma;
}
function x1() {
  const r = document.createElement("canvas"), s = document.createElement("canvas"), o = r.getContext?.("webgl2", {
    antialias: !1,
    depth: !1,
    stencil: !1
  }), c = s.getContext?.("2d");
  if (!o || !c) return null;
  const u = (y, ...p) => {
    const w = o.createProgram();
    for (const [S, E] of [[o.VERTEX_SHADER, p1], [o.FRAGMENT_SHADER, y]]) {
      const j = o.createShader(S);
      o.shaderSource(j, E), o.compileShader(j), o.attachShader(w, j);
    }
    return o.linkProgram(w), o.getProgramParameter(w, o.LINK_STATUS) ? (o.useProgram(w), o.uniform1i(o.getUniformLocation(w, "under"), 0), o.uniform1i(o.getUniformLocation(w, "field"), 1), {
      program: w,
      at: Object.fromEntries(p.map((S) => [S, o.getUniformLocation(w, S)]))
    }) : null;
  }, g = u(m1, "size", "window", "origin", "scale", "reach", "split"), h = u(v1, "stride"), v = u(b1, "saturation", "gain", "tint");
  if (!g || !h || !v) return null;
  o.pixelStorei(o.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !0), o.enable(o.SCISSOR_TEST);
  const m = ei(o), b = o.createFramebuffer();
  return r.addEventListener("webglcontextlost", () => {
    Ma = void 0;
  }), {
    canvas: r,
    gl: o,
    bend: g,
    soften: h,
    finish: v,
    under: m,
    largest: Number(o.getParameter(o.MAX_TEXTURE_SIZE)) || 4096,
    drawn: /* @__PURE__ */ new Map(),
    frame: b,
    paper: s,
    pen: c
  };
}
function ei(r) {
  const s = r.createTexture();
  return r.bindTexture(r.TEXTURE_2D, s), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_MIN_FILTER, r.LINEAR), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_MAG_FILTER, r.LINEAR), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_WRAP_S, r.CLAMP_TO_EDGE), r.texParameteri(r.TEXTURE_2D, r.TEXTURE_WRAP_T, r.CLAMP_TO_EDGE), s;
}
const um = (r, s) => r?.endsWith("%") ? parseFloat(r) / 100 : r === "left" || r === "top" ? 0 : r === "right" || r === "bottom" ? 1 : s;
function Xd(r, s, o) {
  r.beginPath(), o > 0 && r.roundRect ? r.roundRect(s.x, s.y, s.width, s.height, Math.min(o, s.width / 2, s.height / 2)) : r.rect(s.x, s.y, s.width, s.height);
}
function is(r, s, o, c, u, g, h, v) {
  if (!o || !c || !u.width || !u.height) return;
  let m = u.width, b = u.height;
  const y = Math.max(u.width / o, u.height / c), p = Math.min(u.width / o, u.height / c), w = g === "cover" ? y : g === "contain" ? p : g === "scale-down" ? Math.min(1, p) : g === "none" ? 1 : 0;
  w && (m = o * w, b = c * w);
  const [S, E] = h.split(" ");
  r.save(), Xd(r, u, v), r.clip(), r.drawImage(s, u.x + (u.width - m) * um(S, 0.5), u.y + (u.height - b) * um(E, 0.5), m, b), r.restore();
}
function Km(r) {
  const s = [];
  let o = 0, c = 0;
  for (let u = 0; u < r.length; u++) r[u] === "(" ? o++ : r[u] === ")" ? o-- : r[u] === "," && !o && (s.push(r.slice(c, u).trim()), c = u + 1);
  return s.push(r.slice(c).trim()), s;
}
const y1 = {
  top: 0,
  right: 90,
  bottom: 180,
  left: 270
};
function w1(r, s, o) {
  const c = /^linear-gradient\((.*)\)$/s.exec(s)?.[1];
  if (!c) return null;
  const u = Km(c);
  let g = 180;
  const h = u[0];
  if (/^-?[\d.]+deg$/.test(h))
    g = parseFloat(h), u.shift();
  else if (h.startsWith("to ")) {
    const [j, N] = h.slice(3).split(" ");
    if (N === void 0) g = y1[j] ?? 180;
    else {
      const D = j === "left" || N === "left" ? -1 : 1, k = j === "top" || N === "top" ? 1 : -1;
      g = Math.atan2(D * o.height, k * o.width) * 180 / Math.PI;
    }
    u.shift();
  }
  const v = g * Math.PI / 180, m = Math.sin(v), b = -Math.cos(v), y = (Math.abs(o.width * m) + Math.abs(o.height * b)) / 2, p = o.x + o.width / 2, w = o.y + o.height / 2, S = r.createLinearGradient(p - m * y, w - b * y, p + m * y, w + b * y), E = u.map((j) => {
    const N = /^(.*?)\s+(-?[\d.]+)(%|px)$/.exec(j);
    return N ? {
      colour: N[1],
      at: N[3] === "%" ? parseFloat(N[2]) / 100 : parseFloat(N[2]) / (2 * y)
    } : {
      colour: j,
      at: NaN
    };
  });
  if (E.length < 2) return null;
  Number.isNaN(E[0].at) && (E[0].at = 0), Number.isNaN(E.at(-1).at) && (E.at(-1).at = 1);
  for (let j = 1; j < E.length; j++) {
    if (!Number.isNaN(E[j].at)) continue;
    let N = j;
    for (; Number.isNaN(E[N].at); ) N++;
    for (let D = j; D < N; D++) E[D].at = E[j - 1].at + (E[N].at - E[j - 1].at) * (D - j + 1) / (N - j + 1);
  }
  try {
    let j = 0;
    for (const N of E) S.addColorStop(j = h1(Math.max(N.at, j), 0, 1), N.colour);
  } catch {
    return null;
  }
  return S;
}
const dm = /* @__PURE__ */ new Map();
function fm(r, s) {
  let o = dm.get(r);
  return o || (o = new Image(), o.crossOrigin = "anonymous", o.src = r, dm.set(r, o)), o.complete || o.addEventListener("load", s, { once: !0 }), o;
}
const S1 = [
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
function E1(r, s) {
  const o = r.cloneNode(!0), c = [r, ...r.querySelectorAll("*")], u = [o, ...o.querySelectorAll("*")];
  c.forEach((h, v) => {
    const m = h === r ? s : getComputedStyle(h);
    for (const b of S1) u[v].style.setProperty(b, m.getPropertyValue(b));
  });
  const g = r.getBoundingClientRect();
  o.setAttribute("xmlns", "http://www.w3.org/2000/svg"), o.setAttribute("width", String(g.width || 1)), o.setAttribute("height", String(g.height || 1));
  for (const h of [
    "width",
    "height",
    "transform",
    "translate",
    "rotate",
    "scale"
  ]) o.style.removeProperty(h);
  return o.style.color = s.color, `data:image/svg+xml,${encodeURIComponent(new XMLSerializer().serializeToString(o))}`;
}
const Jm = (r) => r === "transparent" || /,\s*0\)$|\/\s*0\)$/.test(r);
function T1(r, s, o, c, u) {
  const g = parseFloat(s.borderTopLeftRadius) || 0, h = s.backgroundColor, v = Km(s.backgroundImage).at(-1), m = /^url\(["']?(.*?)["']?\)$/.exec(v)?.[1], b = m ? fm(m, c) : null, y = !Jm(h);
  if (y || v !== "none") {
    const S = s.backgroundSize.split(",").at(-1).trim(), E = s.backgroundPosition.split(",").at(-1).trim();
    u.push({
      element: r,
      alpha: o,
      media: b ?? void 0,
      paint(j, N) {
        if (y && (j.fillStyle = h, Xd(j, N, g), j.fill()), b) {
          if (!this.barred && b.complete && b.naturalWidth) {
            const k = S === "cover" || S === "contain" ? S : S === "auto" ? "none" : "fill";
            is(j, b, b.naturalWidth, b.naturalHeight, N, k, E, g);
          }
          return;
        }
        const D = w1(j, v, N);
        D && (j.fillStyle = D, Xd(j, N, g), j.fill());
      }
    });
  }
  const p = s.objectFit, w = s.objectPosition;
  if (r instanceof HTMLImageElement)
    r.complete || r.addEventListener("load", c, { once: !0 }), u.push({
      element: r,
      alpha: o,
      media: r,
      paint(S, E) {
        !this.barred && r.complete && r.naturalWidth && is(S, r, r.naturalWidth, r.naturalHeight, E, p, w, g);
      }
    });
  else if (r instanceof HTMLVideoElement) u.push({
    element: r,
    alpha: o,
    media: r,
    live: () => `${r.currentTime}|${r.readyState}`,
    paint(S, E) {
      !this.barred && r.readyState >= 2 && is(S, r, r.videoWidth, r.videoHeight, E, p, w, g);
    }
  });
  else if (r instanceof SVGSVGElement) {
    const S = fm(E1(r, s), c);
    u.push({
      element: r,
      alpha: o,
      paint(E, j) {
        S.complete && S.naturalWidth && E.drawImage(S, j.x, j.y, j.width, j.height);
      }
    });
  } else if (r instanceof HTMLCanvasElement) {
    let S = 0;
    u.push({
      element: r,
      alpha: o,
      media: r,
      live: () => S++,
      paint(E, j) {
        !this.barred && r.width && r.height && is(E, r, r.width, r.height, j, "fill", w, g);
      }
    });
  }
}
function _1(r, s, o, c) {
  const u = [], g = document.createRange(), h = o.measureText("x"), v = h.fontBoundingBoxAscent ?? h.actualBoundingBoxAscent, m = h.fontBoundingBoxDescent ?? h.actualBoundingBoxDescent, b = s.textTransform === "uppercase", y = s.textTransform === "lowercase";
  let p = null, w = 0, S = 0, E = 0;
  for (const j of r.data) {
    g.setStart(r, E), g.setEnd(r, E += j.length);
    const N = g.getClientRects()[0];
    if (!N || !N.width || !j.trim()) {
      p = null;
      continue;
    }
    if (p && (Math.abs(N.top - S) > N.height / 2 || N.left < w - 1) && (p = null), !p) {
      const D = N.top + (N.height - v - m) / 2 + v;
      u.push(p = {
        text: "",
        x: N.left - c.left,
        y: D - c.top
      }), S = N.top;
    }
    p.text += b ? j.toUpperCase() : y ? j.toLowerCase() : j, w = N.right;
  }
  return u;
}
function M1(r, s, o, c, u, g) {
  if (!r.data.trim()) return;
  const h = s.getBoundingClientRect(), v = s instanceof HTMLElement && s.offsetHeight ? h.height / s.offsetHeight : 1, m = `${o.fontStyle} ${o.fontWeight} ${parseFloat(o.fontSize) * v}px ${o.fontFamily}`, b = o.letterSpacing === "normal" ? "0px" : `${parseFloat(o.letterSpacing) * v}px`, y = o.webkitTextFillColor || o.color;
  u.font = m;
  const p = _1(r, o, u, h);
  !p.length || Jm(y) || g.push({
    element: s,
    alpha: c,
    paint(w, S) {
      w.font = m, w.fillStyle = y, w.textBaseline = "alphabetic", "letterSpacing" in w && (w.letterSpacing = b);
      for (const E of p) w.fillText(E.text, S.x + E.x, S.y + E.y);
      "letterSpacing" in w && (w.letterSpacing = "0px");
    }
  });
}
const $d = /* @__PURE__ */ new Map();
function z1(r) {
  const s = $d.get(r);
  if (s) return s;
  const o = {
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
    o.stale = !0;
  }, u = new MutationObserver((m) => {
    m.some((b) => !(b.target instanceof Element) || !b.target.closest(".lg-drawn")) && c();
  });
  u.observe(r, {
    subtree: !0,
    childList: !0,
    characterData: !0,
    attributes: !0
  });
  const g = new ResizeObserver(c);
  g.observe(r), window.addEventListener("resize", c), r.addEventListener("load", c, !0), document.fonts?.addEventListener?.("loadingdone", c);
  const h = new MutationObserver(c);
  h.observe(document.documentElement, { attributes: !0 });
  const v = matchMedia("(prefers-color-scheme: dark)");
  return v.addEventListener?.("change", c), o.stop = () => {
    h.disconnect(), v.removeEventListener?.("change", c), u.disconnect(), g.disconnect(), window.removeEventListener("resize", c), r.removeEventListener("load", c, !0), document.fonts?.removeEventListener?.("loadingdone", c);
    const { whole: m } = o;
    m && m.of === Ma && m.of.gl.deleteTexture(m.texture), o.whole = null;
  }, $d.set(r, o), o;
}
function N1(r, s) {
  r.stale = !1, r.version++;
  const o = r.pieces = [], c = () => {
    r.version++;
  }, u = (g, h) => {
    const v = getComputedStyle(g);
    if (v.display === "none" || g.classList.contains("lg-drawn") || (h *= parseFloat(v.opacity) || 0, h <= 0)) return;
    const m = v.visibility !== "hidden";
    if (m && T1(g, v, h, c, o), !(g instanceof SVGSVGElement))
      for (const b of g.childNodes) b instanceof Element ? u(b, h) : m && b instanceof Text && M1(b, g, v, h, s, o);
  };
  u(r.source, 1);
}
function j1(r, s, o) {
  if (r.measured === s) return;
  r.measured = s, r.stale && N1(r, o);
  const c = r.from = r.source.getBoundingClientRect();
  let u = `${r.version}`;
  r.boxes = r.pieces.map((g) => {
    const h = g.element.getBoundingClientRect();
    return u += `|${(h.x - c.x).toFixed(2)},${(h.y - c.y).toFixed(2)},${h.width.toFixed(2)},${h.height.toFixed(2)}`, g.live && (u += `,${g.live()}`), h;
  }), r.key = u;
}
function A1(r) {
  const s = document.createElement("canvas");
  s.width = s.height = 1;
  const o = s.getContext("2d");
  try {
    return o.drawImage(r, 0, 0, 1, 1), o.getImageData(0, 0, 1, 1), !0;
  } catch {
    return !1;
  }
}
function Fm(r, s, o, c, u, g, h, v, m) {
  const { gl: b, pen: y, paper: p } = r, w = s.from;
  (p.width !== h || p.height !== v) && (p.width = h, p.height = v);
  const S = () => {
    y.setTransform(1, 0, 0, 1, 0, 0), y.clearRect(0, 0, h, v), y.setTransform(g, 0, 0, g, -c * g, -u * g), y.save(), y.beginPath(), y.rect(w.x, w.y, w.width, w.height), y.clip(), s.pieces.forEach((j, N) => {
      const D = s.boxes[N];
      m && (D.right < m.left || D.left > m.right || D.bottom < m.top || D.top > m.bottom) || (y.globalAlpha = j.alpha, j.paint(y, D));
    }), y.restore();
  }, E = () => {
    b.activeTexture(b.TEXTURE0), b.bindTexture(b.TEXTURE_2D, o), b.texImage2D(b.TEXTURE_2D, 0, b.RGBA, b.RGBA, b.UNSIGNED_BYTE, p);
  };
  S();
  try {
    return E(), !0;
  } catch {
    for (const j of s.pieces) j.media && !j.barred && (j.barred = !A1(j.media));
    p.width = h, S();
    try {
      return E(), !0;
    } catch {
      return !1;
    }
  }
}
const C1 = 1 << 23;
function R1(r, s, o) {
  const { width: c, height: u } = s.from;
  if (!c || !u || s.pieces.some((m) => m.live)) return null;
  const g = Math.min(o, r.largest / Math.max(c, u), Math.sqrt(C1 / (c * u)));
  if (g < Math.min(o, 2)) return null;
  const h = `${s.key}|${g}`;
  let v = s.whole;
  return v?.of === r && v.key === h ? v : (v?.of !== r && (v = s.whole = {
    texture: ei(r.gl),
    of: r,
    key: "",
    density: 0,
    across: 0,
    down: 0
  }), v.key = "", v.density = g, v.across = Math.ceil(c * g), v.down = Math.ceil(u * g), Fm(r, s, v.texture, s.from.x, s.from.y, g, v.across, v.down, null) ? (r.paper.width = r.paper.height = 0, v.key = h, v) : null);
}
const zs = /* @__PURE__ */ new Set();
let Vd = 0, Qd = 0;
function Wm() {
  Qd++;
  for (const r of zs) r.draw(Qd);
  Vd = zs.size ? requestAnimationFrame(Wm) : 0;
}
const rs = /* @__PURE__ */ new Map();
function O1(r, s) {
  r.fillStyle = "#0000", r.fillStyle = s;
  const o = String(r.fillStyle);
  if (o.startsWith("#")) {
    const [v, m, b] = [
      1,
      3,
      5
    ].map((y) => parseInt(o.slice(y, y + 2), 16) / 255);
    return [
      v,
      m,
      b,
      1
    ];
  }
  const [c = 0, u = 0, g = 0, h = 1] = (o.match(/[\d.]+/g) ?? []).map(Number);
  return [
    c / 255,
    u / 255,
    g / 255,
    h
  ];
}
function D1(r, s, o) {
  const c = z1(s), u = document.createElement("i");
  u.className = "lg-drawn", u.setAttribute("aria-hidden", "true");
  const g = document.createElement("canvas"), h = g.getContext("2d");
  u.append(g);
  let v = !1, m = null, b = 0, y = 0, p = 0, w = "", S = null, E = null, j = "", N = "";
  const D = () => {
    const H = getComputedStyle(r);
    if (m = nn(r, H), !m) return;
    ({ reach: b, dispersion: y } = sf(H, m, o));
    const A = parseFloat(H.getPropertyValue("--lg-blur"));
    p = Number.isFinite(A) ? A : 3;
    const _ = Math.min(devicePixelRatio || 1, 2), O = [
      m.width,
      m.height,
      m.radius,
      m.exponent ?? 2,
      _,
      JSON.stringify(o)
    ].join("|");
    O !== w && (S = null), w = O;
    const K = [
      O,
      b,
      y,
      p
    ].join("|");
    K !== N && (N = K, j = "");
  }, k = (H) => {
    if (S && E === H) return S;
    let A = rs.get(w);
    if (!A) {
      rs.size > 32 && rs.clear();
      const O = Math.min(devicePixelRatio || 1, 2);
      rs.set(w, A = Hy(m, o, O));
    }
    const { gl: _ } = H;
    return _.activeTexture(_.TEXTURE1), S = ei(_), E = H, _.texImage2D(_.TEXTURE_2D, 0, _.RGBA16F, A.columns, A.rows, 0, _.RGBA, _.FLOAT, A.data), S;
  }, G = { draw(H) {
    const A = Zm();
    if (!A || !h || !m) return;
    u.parentNode !== r && r.prepend(u);
    const _ = r.getBoundingClientRect();
    if (!_.width || !_.height || _.bottom < 0 || _.right < 0 || _.top > innerHeight || _.left > innerWidth) return;
    j1(c, H, A.pen);
    const O = Math.min(devicePixelRatio || 1, 3), K = Math.min(_.width, _.height) / Math.min(m.width, m.height), F = b * K / 2, ie = p * K, J = Math.ceil(F * (1 + 0.2 * y)) + 1, ue = getComputedStyle(r), me = ue.backgroundColor, { gain: le, saturation: I } = Vm(ue), Y = c.from, re = [
      (_.x - Y.x).toFixed(2),
      (_.y - Y.y).toFixed(2),
      _.width.toFixed(2),
      _.height.toFixed(2),
      O,
      F,
      y,
      ie,
      me,
      le,
      I,
      w,
      c.key
    ].join("|");
    if (re === j) return;
    j = re;
    const { gl: V, pen: ge } = A;
    let Te, xe, He, M = 1;
    const W = R1(A, c, O);
    if (W)
      Te = W.texture, xe = [W.across, W.down], He = [(_.x - Y.x) * W.density, (_.y - Y.y) * W.density], M = W.density / O;
    else {
      const C = Math.ceil((_.width + 2 * J) * O), ee = Math.ceil((_.height + 2 * J) * O), de = new DOMRect(_.x - J, _.y - J, _.width + 2 * J, _.height + 2 * J);
      if (!Fm(A, c, A.under, de.x, de.y, O, C, ee, de)) return;
      Te = A.under, xe = [C, ee], He = [J * O, J * O];
    }
    const ne = Math.round(_.width * O), oe = Math.round(_.height * O);
    (A.canvas.width < ne || A.canvas.height < oe) && (A.canvas.width = Math.max(A.canvas.width, ne), A.canvas.height = Math.max(A.canvas.height, oe));
    const he = `${ne}|${oe}`;
    let Z = A.drawn.get(he);
    if (!Z) {
      if (A.drawn.size >= 16) {
        for (const C of A.drawn.values()) for (const ee of C) V.deleteTexture(ee);
        A.drawn.clear();
      }
      Z = [
        ei(V),
        ei(V),
        ei(V)
      ];
      for (const C of Z)
        V.bindTexture(V.TEXTURE_2D, C), V.texImage2D(V.TEXTURE_2D, 0, V.RGBA, ne, oe, 0, V.RGBA, V.UNSIGNED_BYTE, null);
      A.drawn.set(he, Z);
    }
    V.activeTexture(V.TEXTURE1), V.bindTexture(V.TEXTURE_2D, k(A)), V.activeTexture(V.TEXTURE0), V.viewport(0, 0, ne, oe), V.scissor(0, 0, ne, oe), V.bindFramebuffer(V.FRAMEBUFFER, A.frame);
    let se = Te;
    const P = (C, ee) => (V.useProgram(C.program), V.framebufferTexture2D(V.FRAMEBUFFER, V.COLOR_ATTACHMENT0, V.TEXTURE_2D, ee, 0), V.bindTexture(V.TEXTURE_2D, se), se = ee, C.at), ce = P(A.bend, Z[0]);
    V.uniform2f(ce.size, ne, oe), V.uniform2f(ce.window, ...xe), V.uniform2f(ce.origin, ...He), V.uniform1f(ce.scale, M), V.uniform1f(ce.reach, F * O), V.uniform1f(ce.split, y), V.drawArrays(V.TRIANGLES, 0, 3);
    const Se = ie * O;
    Se >= 0.2 && (V.uniform2f(P(A.soften, Z[1]).stride, Se / ne, 0), V.drawArrays(V.TRIANGLES, 0, 3), V.uniform2f(P(A.soften, Z[2]).stride, 0, Se / oe), V.drawArrays(V.TRIANGLES, 0, 3)), V.bindFramebuffer(V.FRAMEBUFFER, null), V.clearColor(0, 0, 0, 0), V.clear(V.COLOR_BUFFER_BIT), V.useProgram(A.finish.program), V.bindTexture(V.TEXTURE_2D, se), V.uniform1f(A.finish.at.saturation, I), V.uniform1f(A.finish.at.gain, le), V.uniform4f(A.finish.at.tint, ...O1(ge, me)), V.drawArrays(V.TRIANGLES, 0, 3), g.width !== ne || g.height !== oe ? (g.width = ne, g.height = oe) : h.clearRect(0, 0, ne, oe), h.drawImage(A.canvas, 0, A.canvas.height - oe, ne, oe, 0, 0, ne, oe);
  } }, R = {
    setActive(H) {
      H !== v && (v = H, v ? (D(), r.prepend(u), r.setAttribute("data-drawn", ""), c.lenses.add(G), zs.add(G), G.draw(Qd), Vd || (Vd = requestAnimationFrame(Wm))) : (u.remove(), r.removeAttribute("data-drawn"), c.lenses.delete(G), zs.delete(G)));
    },
    update() {
    },
    refit() {
      v && D();
    },
    destroy() {
      R.setActive(!1), S && E && E === Ma && E.gl.deleteTexture(S), S = null, !c.lenses.size && (c.stop(), $d.delete(s));
    }
  };
  return R;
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
}, pl = (r, s, o) => Math.min(o, Math.max(s, r)), bs = 1.22, U1 = 0.5;
function H1({ width: r, height: s, radius: o, exponent: c = 2 }, u, g, h = [
  0,
  0,
  0,
  0
]) {
  const v = Math.max(1, Math.round(r * g)), m = Math.max(1, Math.round(s * g)), b = new Uint8ClampedArray(v * m * 4), y = r / 2, p = s / 2, w = pl(o, 0, Math.min(y, p)), S = 0.5 / g, E = {
    distance: 0,
    x: 0,
    y: 0
  }, j = 2 * bs + 2 / g;
  for (let N = 0; N < m; N++) {
    const D = (N + 0.5) / m * s - p, k = p - Math.abs(D), G = k > j ? y - Math.max(j, k < w ? w : 0) : 0, R = G > 0 ? Math.ceil((y - G) / r * v) : v, H = v - R;
    for (let A = 0; A < v; A++) {
      A === R && H > R && (A = H);
      const _ = (A + 0.5) / v * r - y;
      Os(_, D, y, p, w, c, E);
      const O = -E.distance;
      if (O < -S || O > 2 * bs) continue;
      const K = Math.sign(_) * E.x, F = Math.sign(D) * E.y, ie = Math.abs(K + F), J = Math.max(0, O) / (bs * Math.sqrt(Math.max(1, ie))), ue = pl((O + S) * g, 0, 1), me = pl((Math.min(U1, O + S) - Math.max(0, O - S)) * g, 0, 1), le = J < 1 ? u * Math.min(1, ie) ** 1.5 * (1 - J ** 1.5) * ue : 0, I = h[3] * me * (1 - le), Y = le + I;
      if (Y <= 0) continue;
      const re = (N * v + A) * 4;
      for (let V = 0; V < 3; V++) b[re + V] = Math.round((255 * le + h[V] * I) / Y);
      b[re + 3] = Math.round(255 * Y);
    }
  }
  return {
    columns: v,
    rows: m,
    data: b
  };
}
function L1(r, s) {
  r.fillStyle = "#0000", r.fillStyle = s;
  const o = String(r.fillStyle);
  if (o.startsWith("#")) {
    const [v, m, b] = [
      1,
      3,
      5
    ].map((y) => parseInt(o.slice(y, y + 2), 16));
    return [
      v,
      m,
      b,
      1
    ];
  }
  const [c = 0, u = 0, g = 0, h = 1] = (o.match(/[\d.]+/g) ?? []).map(Number);
  return [
    c,
    u,
    g,
    h
  ];
}
const k1 = 0.31, B1 = 2.1, xs = 7;
function q1({ width: r, height: s, radius: o, exponent: c = 2 }, u, g) {
  const h = Math.max(1, Math.round(r * g)), v = Math.max(1, Math.round(s * g)), m = new Uint8ClampedArray(h * v * 4), b = r / 2, y = s / 2, p = pl(o, 0, Math.min(b, y)), w = 0.5 / g, S = {
    distance: 0,
    x: 0,
    y: 0
  }, E = xs + 2 / g;
  for (let j = 0; j < v; j++) {
    const N = (j + 0.5) / v * s - y;
    if (!(y - Math.abs(N) > E))
      for (let D = 0; D < h; D++) {
        Os((D + 0.5) / h * r - b, N, b, y, p, c, S);
        const k = -S.distance;
        if (k < -w || k > xs) continue;
        const G = S.y;
        if (G <= 0) continue;
        const R = Math.max(0, k), H = R / bs, A = H < 1 ? 1 - H ** 1.5 : 0, _ = k1 * Math.exp(-R / B1) * (1 - R / xs), O = u * G ** 3 * Math.max(A, _) * pl((k + w) * g, 0, 1);
        if (O <= 0) continue;
        const K = (j * h + D) * 4;
        m[K] = m[K + 1] = m[K + 2] = 255, m[K + 3] = Math.round(255 * O);
      }
  }
  return {
    columns: h,
    rows: v,
    data: m
  };
}
const gm = /* @__PURE__ */ new Map();
let os;
function Zd(r, s, o, c) {
  const u = [
    r.width,
    r.height,
    r.radius,
    r.exponent ?? 2,
    s,
    o ?? "along",
    c
  ].join("|");
  let g = gm.get(u);
  if (!g) {
    const { columns: h, rows: v, data: m } = o ? H1(r, s, c, o) : q1(r, s, c), b = document.createElement("canvas");
    b.width = h, b.height = v;
    const y = b.getContext("2d", { willReadFrequently: !0 });
    if (!y) return;
    const p = y.createImageData(h, v);
    p.data.set(m), y.putImageData(p, 0, 0), g = b.toDataURL(), gm.set(u, g);
  }
  return g;
}
const G1 = 3, zd = 2;
function Y1(r, s, o, c) {
  const u = pl(r.radius, 0, Math.min(r.width, r.height) / 2), g = 2 * (u + (o ? G1 : xs)) + zd, h = r.width > g, v = r.height > g;
  if (!h && !v) return Zd(r, s, o, c);
  const m = {
    ...r,
    width: h ? Math.ceil(g) : r.width,
    height: v ? Math.ceil(g) : r.height,
    radius: u
  }, b = Zd(m, s, o, c);
  if (!b) return;
  const y = (w, S, E) => {
    const j = E ? (S - zd) / 2 : w / 2, N = [[
      0,
      j,
      0,
      j
    ], [
      w - j,
      j,
      S - j,
      j
    ]];
    return E && N.push([
      j,
      w - 2 * j,
      j,
      zd
    ]), N;
  };
  let p = "";
  for (const [w, S, E, j] of y(r.width, m.width, h)) for (const [N, D, k, G] of y(r.height, m.height, v)) p += `<svg x='${w}' y='${N}' width='${S}' height='${D}' viewBox='${E} ${k} ${j} ${G}' preserveAspectRatio='none'><use href='#tile'/></svg>`;
  return "data:image/svg+xml," + encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='${r.width}' height='${r.height}'><defs><image id='tile' width='${m.width}' height='${m.height}' preserveAspectRatio='none' href='${b}'/></defs>${p}</svg>`);
}
const Wn = /* @__PURE__ */ new Map(), ys = /* @__PURE__ */ new WeakMap(), X1 = 96;
function $1(r, s) {
  const o = () => {
    ys.get(r) === s && (ys.delete(r), r.hasAttribute("data-rim") && r.style.setProperty("--lg-rim", `url("${s}")`));
  };
  if (ys.set(r, s), r.style.getPropertyValue("--lg-rim") === `url("${s}")`) return o();
  let c = Wn.get(s);
  if (Wn.delete(s), Wn.set(s, c ?? (c = Object.assign(new Image(), { src: s }))), Wn.size > X1 && Wn.delete(Wn.keys().next().value), c.complete) return o();
  (c.decode?.() ?? Promise.reject()).then(o, o);
}
function Kl(r, s = !1, o = !1) {
  const c = getComputedStyle(r), u = nn(r, c);
  if (os ?? (os = document.createElement("canvas").getContext("2d")), !u || !os) return;
  const g = parseFloat(c.getPropertyValue("--lg-rim-shine")), h = Number.isFinite(g) ? pl(g, 0, 1) : 0.13, v = c.getPropertyValue("--lg-rim-lit").trim() === "along" ? null : L1(os, c.getPropertyValue("--lg-edge").trim() || "transparent"), m = (s ? Y1 : Zd)(u, h, v, Math.min(devicePixelRatio || 1, 3));
  if (m) {
    if (o && r.hasAttribute("data-rim") && !ai()) return $1(r, m);
    ys.delete(r), r.style.setProperty("--lg-rim", `url("${m}")`), r.setAttribute("data-rim", "");
  }
}
function Im(r) {
  r.hasAttribute("data-rim") || Kl(r);
}
const V1 = /color$|^fill$|^stroke$|shadow$/, Q1 = '[class^="lg-"], [class*=" lg-"]';
function Z1() {
  for (const r of document.getAnimations?.() ?? []) {
    const s = r.transitionProperty;
    !s || !V1.test(s) || r.effect?.target?.closest(Q1) && r.finish();
  }
}
const ss = /* @__PURE__ */ new Set();
let cs;
function Pm(r) {
  if (ss.add(r), !cs) {
    const s = () => {
      Z1(), ss.forEach((u) => u());
    }, o = new MutationObserver(s);
    o.observe(document.documentElement, {
      attributes: !0,
      attributeFilter: ["data-theme"],
      subtree: !0
    });
    const c = matchMedia("(prefers-color-scheme: dark)");
    c.addEventListener?.("change", s), cs = () => {
      o.disconnect(), c.removeEventListener?.("change", s);
    };
  }
  return () => {
    ss.delete(r), !ss.size && (cs?.(), cs = void 0);
  };
}
const K1 = 100, J1 = 1e3, ev = 120;
let hm = -1 / 0, Nd = 0;
const F1 = (r) => !!r.closest("dialog, [popover], .lg-menu-card, .lg-combobox-card");
function W1(r) {
  const s = r.getBoundingClientRect();
  return !(!s.width || !s.height || s.bottom <= 0 || s.right <= 0 || s.top >= innerHeight || s.left >= innerWidth);
}
function ff(r, s, o, c, u, g = !1, h = !1) {
  let v, m = !1, b = !1;
  const y = () => {
    m = !0, s();
  }, p = (S) => {
    const E = setTimeout(() => {
      v = yr(S);
    }, ev);
    v = () => clearTimeout(E);
  }, w = new ResizeObserver(() => {
    if (c?.(), !m && b && !g) return;
    if (v?.(), m && u)
      return u(), p(s);
    const S = performance.now();
    S - hm > J1 && (hm = S, Nd = 0);
    const E = !m && F1(r);
    if (!m && (h || !E && Nd < K1) && W1(r)) {
      v = void 0, m = !0, s(), Nd += performance.now() - S;
      return;
    }
    if (!m && g && (b || E)) return p(y);
    b = !0, v = yr(y);
  });
  return w.observe(r), {
    refit: () => {
      m && s();
    },
    stop: () => {
      v?.(), w.disconnect();
      for (const S of o) r.style.removeProperty(S);
    }
  };
}
const pm = {
  refit() {
  },
  stop() {
  }
}, ai = () => /Chrom(?:e|ium)\//.test(navigator.userAgent), ri = "data-glisse-backdrop";
let Ns = null;
function Kd(r, s) {
  const o = [];
  let c = 0, u = 0;
  for (let g = 0; g <= r.length; g++) {
    const h = r[g] ?? "";
    if (h === "(") c++;
    else if (h === ")") c--;
    else {
      if (g < r.length && (c || !s.test(h))) continue;
      g > u && o.push(r.slice(u, g)), u = g + 1;
    }
  }
  return o;
}
function sl(r = "", s) {
  const o = Kd(r, /\s/);
  if (o.length > 1) {
    let v = 0, m = 1;
    for (const b of o) b === "+" || b === "-" ? m = b === "-" ? -1 : 1 : v += m * sl(b, s);
    return v;
  }
  const [, c, u] = /^(calc|min|max|clamp|)\((.*)\)$/.exec(r) ?? [];
  if (u === void 0) {
    const [, v, m] = /^(-?[\d.]+(?:e[+-]?\d+)?)(px|%)$/.exec(r) ?? [];
    return m ? +v * (m === "%" ? s / 100 : 1) : NaN;
  }
  if (!c || c === "calc") return sl(u, s);
  const [g = NaN, ...h] = Kd(u, /,/).map((v) => sl(v.trim(), s));
  return c === "clamp" ? Math.max(g, Math.min(h[0] ?? NaN, h[1] ?? NaN)) : Math[c](g, ...h);
}
const or = (r) => Kd(r, /[\s,]/);
function I1(r, s, o) {
  const [, c, u = ""] = /^(inset|circle|ellipse|polygon)\((.*)\)/.exec(r) ?? [];
  let g = [];
  if (c === "inset") {
    const [h = "0px", v = h, m = h, b = v] = or(u.split(/\s+round\s/)[0]);
    g = [
      sl(h, o),
      sl(v, s),
      sl(m, o),
      sl(b, s)
    ];
  } else if (c === "polygon") {
    const h = or(u.replace(/^(?:nonzero|evenodd),/, "")), v = h.filter((b, y) => y % 2 === 0).map((b) => sl(b, s)), m = h.filter((b, y) => y % 2).map((b) => sl(b, o));
    g = [
      Math.min(...m),
      s - Math.max(...v),
      o - Math.max(...m),
      Math.min(...v)
    ];
  } else if (c) {
    const [h = "", v = "50% 50%"] = u.split(/\s*\bat\s+/), [m = NaN, b = NaN] = or(v).map((w, S) => sl(w, S ? o : s)), [y = NaN, p = y] = c === "circle" ? [sl(or(h)[0], Math.hypot(s, o) / Math.SQRT2)] : or(h).map((w, S) => sl(w, S ? o : s));
    g = [
      b - p,
      s - m - y,
      o - b - p,
      m - y
    ];
  }
  return [
    0,
    1,
    2,
    3
  ].map((h) => Math.max(0, g[h]) || 0);
}
function P1(r) {
  let [s, o, c, u] = [
    1,
    0,
    0,
    1
  ];
  for (; r; r = r.parentElement) {
    const { transform: g = "", rotate: h = "", scale: v = "" } = getComputedStyle(r), m = g.slice(g.indexOf("(") + 1).split(",").map(parseFloat);
    let [b = 1, y = 0, p = 0, w = 1] = g.startsWith("matrix3d") ? [
      m[0],
      m[1],
      m[4],
      m[5]
    ] : g.startsWith("matrix") ? m : [];
    const [S = 1, E = S] = v.split(" ").map(parseFloat).filter(isFinite);
    [b, y, p, w] = [
      b * S,
      y * E,
      p * S,
      w * E
    ];
    const [, j, N] = /^(?:z |0 0 1 )?(-?[\d.]+(?:e[+-]?\d+)?)(deg|grad|rad|turn)$/.exec(h) ?? [];
    if (!N && /\d*[1-9]/.test(h)) return !1;
    const D = +(j ?? 0) * Math.PI / {
      deg: 180,
      grad: 200,
      rad: Math.PI,
      turn: 0.5
    }[N ?? "deg"], [k, G] = [Math.cos(D), Math.sin(D)];
    [b, y, p, w] = [
      k * b - G * y,
      G * b + k * y,
      k * p - G * w,
      G * p + k * w
    ], [s, o, c, u] = [
      b * s + p * o,
      y * s + w * o,
      b * c + p * u,
      y * c + w * u
    ];
  }
  return s > Math.abs(o) && u > Math.abs(c);
}
const e2 = /^(img|video|canvas|svg)$/i;
function tv(r) {
  const s = Ns?.get(r);
  if (s) return s;
  let { left: o, top: c, right: u, bottom: g } = r.getBoundingClientRect();
  for (let v = r; v && v !== document.documentElement; v = v.parentElement) {
    const m = getComputedStyle(v), b = m.clipPath && m.clipPath !== "none" ? m.clipPath : "", y = v === r ? "" : `${m.overflow} ${m.overflowX} ${m.overflowY} ${m.contain} ${m.contentVisibility}`, p = m.contentVisibility === "hidden" && (v !== r || e2.test(v.tagName));
    if (!b && !p && !/hidden|clip|auto|scroll|paint|strict|content/.test(y)) continue;
    p && (u = o);
    const w = v.getBoundingClientRect(), S = v.offsetWidth || w.width, E = v.offsetHeight || w.height;
    let j = I1(b, S, E);
    j.some(Boolean) && !P1(v) && (j = [
      0,
      0,
      0,
      0
    ]);
    const [N, D, k, G] = j.map((R, H) => R * ((H % 2 ? w.width / S : w.height / E) || 1));
    o = Math.max(o, w.left + G), c = Math.max(c, w.top + N), u = Math.min(u, w.right - D), g = Math.min(g, w.bottom - k);
  }
  const h = new DOMRect(o, c, Math.max(0, u - o), Math.max(0, g - c));
  return Ns?.set(r, h), h;
}
function Jd(r, s) {
  const o = tv(s);
  return o.left < r.right && o.right > r.left && o.top < r.bottom && o.bottom > r.top && o.left <= r.left + 1 && o.right >= r.right - 1 && o.top <= r.top + 1 && o.bottom >= r.bottom - 1;
}
const lv = (r) => {
  const s = r.parentElement;
  return s?.hasAttribute("data-lg-extent") ? s : null;
};
function Fd(r, s = r.getBoundingClientRect()) {
  const o = lv(r);
  if (!o) return s;
  const c = o.getBoundingClientRect(), u = Math.min(s.left, c.left), g = Math.min(s.top, c.top);
  return new DOMRect(u, g, Math.max(s.right, c.right) - u, Math.max(s.bottom, c.bottom) - g);
}
function av(r) {
  const s = Fd(r), o = (c) => !c.contains(r) && !r.contains(c) && !(c instanceof SVGElement && c.ownerSVGElement) && Jd(s, c);
  for (let c = r.parentElement; c && c !== document.documentElement; c = c.parentElement) {
    const u = [...c.querySelectorAll(`[${ri}]`)].find(o);
    if (u) return u;
  }
  return null;
}
const mr = /* @__PURE__ */ new Set();
let ti = 0;
function nv() {
  Ns = /* @__PURE__ */ new Map();
  for (const r of [...mr]) r();
  Ns = null, cancelAnimationFrame(ti), ti = mr.size ? requestAnimationFrame(nv) : 0;
}
function t2(r) {
  return mr.add(r), ti || (ti = requestAnimationFrame(nv)), () => {
    mr.delete(r), !mr.size && (cancelAnimationFrame(ti), ti = 0);
  };
}
const ws = /* @__PURE__ */ new Set();
let sr, vr;
const tn = /* @__PURE__ */ new Map();
let cr = 0, jd;
const mm = (r) => [...r].some((s) => s instanceof Element && (s.hasAttribute(ri) || !!s.querySelector(`[${ri}]`))), iv = (r) => {
  if (r.offsetWidth !== void 0) return `${r.offsetWidth} ${r.offsetHeight}`;
  const { width: s, height: o } = r.getBoundingClientRect();
  return `${s} ${o}`;
}, vm = () => {
  for (const r of [...ws]) r();
};
function bm() {
  for (const r of [...tn.keys()])
    r.isConnected && r.hasAttribute(ri) || (vr.unobserve(r), tn.delete(r));
  for (const r of document.querySelectorAll(`[${ri}]`))
    tn.has(r) || r instanceof SVGElement && r.ownerSVGElement || (tn.set(r, iv(r)), vr.observe(r));
}
function gf(r) {
  return sr || (sr = new MutationObserver((s) => {
    cr || !s.some((o) => o.type === "attributes" || mm(o.addedNodes) || mm(o.removedNodes)) || (cr = requestAnimationFrame(() => {
      cr = 0, bm(), vm();
    }));
  }), sr.observe(document.documentElement, {
    childList: !0,
    subtree: !0,
    attributes: !0,
    attributeFilter: [ri, qd]
  }), vr = new ResizeObserver(() => {
    let s = !1;
    for (const [o, c] of tn) {
      const u = iv(o);
      u !== c && (tn.set(o, u), s = !0);
    }
    s && (clearTimeout(jd), jd = setTimeout(vm, ev));
  }), bm()), ws.add(r), () => {
    ws.delete(r), !ws.size && (sr?.disconnect(), sr = void 0, vr?.disconnect(), vr = void 0, tn.clear(), cancelAnimationFrame(cr), clearTimeout(jd), cr = 0);
  };
}
const li = /* @__PURE__ */ new Map();
let Wd = 0;
function rv() {
  for (const r of li.values()) r.values().next().value?.update();
  Wd = li.size ? requestAnimationFrame(rv) : 0;
}
function l2(r, s) {
  const o = u1(s);
  o || cm();
  const c = () => {
    const m = Hs(r, s, vs);
    let b = li.get(s);
    return b || li.set(s, b = /* @__PURE__ */ new Set()), b.add(m), Wd || (Wd = requestAnimationFrame(rv)), {
      setActive: m.setActive,
      update: m.update,
      refit: m.refit,
      destroy() {
        const y = li.get(s);
        y?.delete(m), y && !y.size && li.delete(s), m.destroy();
      }
    };
  }, u = () => cm() ? D1(r, s, vs) : c(), g = o ? Qm(r, s, vs, { instead: u }) : u();
  let h = !1;
  o && r.offsetWidth && (h = !0, g.setActive(!0));
  const v = ff(r, () => {
    if (Kl(r), h) return g.refit();
    h = !0, g.setActive(!0);
  }, ["--lg-rim"], () => Im(r), () => Kl(r, !0));
  return {
    refit: v.refit,
    stop: () => {
      v.stop(), g.destroy();
    }
  };
}
const a2 = 8e4;
function n2(r) {
  for (let s = r.parentElement; s; s = s.parentElement) {
    if (s.classList.contains("lg-glass")) return s;
    if (s.hasAttribute("popover") || s.matches("dialog, .lg-menu-card, .lg-combobox-card, .lg-context-menu-card")) return null;
  }
  return null;
}
function Al(r, s = !1, o = !0) {
  const c = T.useRef(null);
  xr(() => {
    const u = r.current;
    u && (s ? Id(u, o && ai()) : (u.toggleAttribute("data-within", !!n2(u)), Kl(u)));
  }, [
    r,
    s,
    o
  ]), xr(() => {
    const u = r.current;
    if (!u) return;
    if (s) {
      const F = ov(u, o);
      return c.current = () => Id(u, o && ai()), () => {
        c.current = null, F();
      };
    }
    let g = 0, h = 0;
    const v = lv(u) ?? u, m = (F) => F ? l2(u, F) : ff(u, () => {
      Kl(u), o && !jl(u) && ai() && v.offsetWidth * v.offsetHeight <= a2 ? (Iy(u, vs, v), g = v.offsetWidth, h = v.offsetHeight) : (u.style.removeProperty("--lg-filter"), g = h = 0);
    }, ["--lg-filter", "--lg-rim"], () => Im(u), () => {
      Kl(u, !0), g && (u.offsetWidth > g + 1 || u.offsetHeight > h + 1) && (u.style.removeProperty("--lg-filter"), g = h = 0);
    }, !0, v !== u), b = () => o && !jl(u) && !u.hasAttribute("data-within") && !u.closest("dialog[data-over]") ? av(u) : null;
    let y = null, p = null, w = pm, S = !1, E, j = [];
    const N = () => {
      const F = y ?? p, ie = Fd(u), J = tv(F), ue = [
        ie.x,
        ie.y,
        ie.width,
        ie.height,
        J.x,
        J.y,
        J.width,
        J.height
      ];
      if (!ue.every((me, le) => me === j[le])) {
        if (j = ue, !y && !F.getClientRects().length) return p = null, void D(null);
        Jd(ie, F) !== !!y && k();
      }
    }, D = (F) => {
      y && A.unobserve(y), p = F ? null : y ?? p, (!p?.isConnected || jl(u)) && (p = null), y = F, y && A.observe(y), j = [], y ?? p ? E ?? (E = t2(N)) : E = void E?.();
    }, k = () => {
      const F = b();
      if (F === y && !S) return void (p && !p.isConnected && D(y));
      S = !1, w.stop(), D(F), w = m(F), Kl(u);
    }, G = u.getBoundingClientRect();
    let R = !1, H = 0;
    const A = new ResizeObserver(() => {
      const F = u.getBoundingClientRect(), ie = !R && !y && (F.left !== G.left || F.top !== G.top || F.width !== G.width || F.height !== G.height);
      ie && (R = !0), y && !Jd(Fd(u, F), y) && (w.stop(), w = pm, D(null), S = !0, Kl(u)), (ie || S) && (cancelAnimationFrame(H), H = requestAnimationFrame(k));
    });
    D(b()), w = m(y), c.current = () => w.refit(), A.observe(u);
    const _ = Pm(() => Kl(u, !1, !0));
    let O = jl(u);
    const K = gf(() => {
      k(), O !== jl(u) && (O = !O, w.refit());
    });
    return () => {
      c.current = null, A.disconnect(), cancelAnimationFrame(H), _(), K(), E?.(), w.stop(), u.removeAttribute("data-rim");
    };
  }, [
    r,
    s,
    o
  ]), T.useEffect(() => c.current?.());
}
const xm = [
  "--lg-filter",
  "--lg-rim",
  "--lg-rim-bright"
];
function ov(r, s) {
  const o = s ? xm : xm.filter((v) => v !== "--lg-filter"), c = () => Id(r, s && ai()), u = ff(r, c, o, () => r.style.getPropertyValue("--lg-rim") || c());
  if (!s) return u.stop;
  let g = jl(r);
  const h = gf(() => {
    g !== jl(r) && (g = !g, u.refit());
  });
  return () => {
    h(), u.stop();
  };
}
const Ad = /* @__PURE__ */ new Map();
function i2(r, s) {
  const o = /* @__PURE__ */ new Float32Array(128);
  let c = 0;
  for (let u = 0; u < o.length; u++) {
    const g = Math.max(1e-3, u / (o.length - 1)), h = (1 - (1 - g) ** 4) ** 0.25, v = Math.atan((1 - g) ** 3 / h ** 3), m = Math.asin(Math.sin(v) / 1.5);
    o[u] = Math.tan(v - m) * (s + h * r), c = Math.max(c, o[u]);
  }
  return {
    samples: o,
    maximum: c
  };
}
function r2({ width: r, height: s, radius: o, exponent: c = 2 }) {
  const u = Math.min(devicePixelRatio || 1, 2), g = pl(Math.min(r, s) * 0.12, 4, 10), { samples: h, maximum: v } = i2(g, pl(Math.min(r, s) * 0.2, 8, 24)), m = document.createElement("canvas");
  m.width = Math.ceil(r * u), m.height = Math.ceil(s * u);
  const b = m.getContext("2d", { willReadFrequently: !0 }), y = b.createImageData(m.width, m.height), p = b.createImageData(m.width, m.height), w = b.createImageData(m.width, m.height), S = {
    distance: 0,
    x: 0,
    y: 0
  };
  for (let N = 0; N < m.height; N++) for (let D = 0; D < m.width; D++) {
    const k = (D + 0.5) * r / m.width - r / 2, G = (N + 0.5) * s / m.height - s / 2;
    Os(k, G, r / 2, s / 2, o, c, S);
    const R = -S.distance, H = S.x * Math.sign(k), A = S.y * Math.sign(G);
    let _ = 0;
    if (R >= 0 && R < g) {
      const ue = R / g * (h.length - 1), me = Math.floor(ue), le = h[me];
      _ = le + (h[Math.min(me + 1, h.length - 1)] - le) * (ue - me);
    }
    const O = (N * m.width + D) * 4;
    y.data[O] = Math.round(127.5 + H * _ / v * 127.5), y.data[O + 1] = Math.round(127.5 + A * _ / v * 127.5), y.data[O + 2] = 128, y.data[O + 3] = 255;
    const K = -(H + A) * Math.SQRT1_2, F = Math.max(K, 0) ** 3, ie = Math.max(-K, 0) ** 3;
    p.data[O] = p.data[O + 1] = p.data[O + 2] = 255;
    let J = 0;
    if (R >= 0) {
      const ue = [
        0.18,
        0.42,
        0.66
      ].map((Y) => Math.exp(-(((R - Y) / 0.22) ** 2))), me = Math.max(...ue);
      J = me * (0.06 + 0.8 * F + 0.35 * ie) * 0.85;
      for (let Y = 0; Y < 3; Y++) p.data[O + Y] = Math.round(255 * (0.65 + 0.35 * (me ? ue[Y] / me : 0)));
      const le = [
        0.4,
        0.5,
        0.6
      ].map((Y) => Math.exp(-(((R - Y) / 0.4) ** 2))), I = Math.max(...le);
      for (let Y = 0; Y < 3; Y++) w.data[O + Y] = Math.round(255 * (0.85 + 0.15 * (I ? le[Y] / I : 0)));
      w.data[O + 3] = Math.round(pl(I * (0.55 + 0.3 * F + 0.15 * ie), 0, 1) * 255);
    }
    p.data[O + 3] = Math.round(pl(J, 0, 1) * 255);
  }
  b.putImageData(y, 0, 0);
  const E = m.toDataURL();
  b.putImageData(p, 0, 0);
  const j = m.toDataURL();
  return b.putImageData(w, 0, 0), {
    displacement: E,
    highlight: j,
    brightHighlight: m.toDataURL(),
    scale: v * 2
  };
}
function o2(r) {
  const { width: s, height: o } = r, c = [
    s,
    o,
    r.radius,
    r.exponent ?? 2
  ].join("-"), u = Ad.get(c);
  if (u) return u;
  const { displacement: g, highlight: h, brightHighlight: v, scale: m } = r2(r), b = `glisse-selection-${Ad.size}`, y = {
    x: 0,
    y: 0,
    width: s,
    height: o
  }, p = Re("filter", {
    id: b,
    ...y,
    filterUnits: "userSpaceOnUse",
    primitiveUnits: "userSpaceOnUse",
    "color-interpolation-filters": "sRGB"
  });
  p.append(Re("feImage", {
    href: g,
    ...y,
    preserveAspectRatio: "none",
    result: "field"
  }));
  for (const [S, E, j] of [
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
  ]) p.append(Re("feDisplacementMap", {
    in: "SourceGraphic",
    in2: "field",
    scale: m * E,
    xChannelSelector: "R",
    yChannelSelector: "G",
    result: `${S}-ray`
  }), Re("feColorMatrix", {
    in: `${S}-ray`,
    type: "matrix",
    values: j,
    result: S
  }));
  p.append(Re("feComposite", {
    in: "r",
    in2: "g",
    operator: "arithmetic",
    k2: 1,
    k3: 1,
    result: "rg"
  }), Re("feComposite", {
    in: "rg",
    in2: "b",
    operator: "arithmetic",
    k2: 1,
    k3: 1
  })), wr().append(p);
  const w = {
    filter: `url("#${b}")`,
    rim: `url("${h}")`,
    brightRim: `url("${v}")`
  };
  return Ad.set(c, w), w;
}
function Id(r, s) {
  const o = nn(r);
  if (!o) return;
  const { filter: c, rim: u, brightRim: g } = o2(o);
  s && jl(r) ? r.style.removeProperty("--lg-filter") : s && r.style.setProperty("--lg-filter", c), r.style.setProperty("--lg-rim", u), r.style.setProperty("--lg-rim-bright", g);
}
const hr = [];
let br = null;
const Cd = (r) => {
  br === r && (br = null, hr.shift()?.());
}, ym = 300, wm = 2400, In = /* @__PURE__ */ new Map(), Rd = /* @__PURE__ */ new WeakMap();
let s2 = 0;
function Ls(r, s = r) {
  const o = av(r);
  o && !Rd.has(o) && Rd.set(o, ++s2);
  const c = r.getBoundingClientRect(), u = (g, h) => h ? (g / h).toFixed(1) : "1.0";
  return [
    r.className,
    r.dataset.variant ?? "",
    "destructive" in r.dataset ? "destructive" : "",
    "tint" in r.dataset ? r.style.getPropertyValue("--lg-tint") : "",
    r.closest("[data-theme]")?.dataset.theme ?? "",
    Math.round(s.getBoundingClientRect().height),
    u(c.width, r.offsetWidth),
    u(c.height, r.offsetHeight),
    o ? Rd.get(o) : 0
  ].join("|");
}
function Sr(r, s, o, c) {
  let u = () => {
  }, g = 0, h = ym, v = -1 / 0, m = !1, b = null, y = !1;
  const p = (_) => {
    b = _, In.set(_, (In.get(_) ?? 0) + 1);
  }, w = () => {
    if (b === null) return;
    const _ = In.get(b) - 1;
    _ ? In.set(b, _) : In.delete(b), b = null;
  }, S = () => {
    br = S, u = Qy(() => {
      const _ = o();
      if (In.has(_))
        return p(_), Cd(S);
      y = !0, r((O) => {
        y = !1, O && p(_), Cd(S);
      });
    });
  }, E = () => {
    m = !1, br ? hr.push(S) : S();
  }, j = () => {
    y = !1, clearTimeout(g), u(), s();
    const _ = hr.indexOf(S);
    _ >= 0 && hr.splice(_, 1), Cd(S);
  }, N = () => {
    j(), w();
    const _ = performance.now();
    m || (h = _ - v > 4 * wm ? ym : Math.min(h * 2, wm)), v = _, m = !0, g = window.setTimeout(E, h);
  }, D = () => document.hidden || N();
  document.addEventListener("visibilitychange", D);
  const k = () => {
    y && (j(), E());
  }, G = [
    gf(N),
    Pm(N),
    Xy(k)
  ];
  E();
  let R = !1;
  const H = () => {
    R = !0, j(), w(), document.removeEventListener("visibilitychange", D), G.forEach((_) => _());
  }, A = () => {
    R || b !== null || m || br === S || hr.includes(S) || E();
  };
  if (c && typeof ResizeObserver < "u") {
    let _ = !rn(c);
    const O = new ResizeObserver(() => {
      const K = !rn(c);
      K && !_ && A(), _ = K;
    });
    O.observe(c), G.push(() => O.disconnect());
  }
  return Object.assign(H, { retry: A });
}
const Ia = {
  grow: 6,
  press: [417.6, 29.2],
  release: [230, 23.7]
}, c2 = {
  grow: 15,
  press: [515, 27.3],
  release: [250, 11.8]
}, Sm = 20, Pd = (r) => getComputedStyle(r).getPropertyValue("--lg-press-stretch").trim() !== "none", u2 = 120;
function ks(r, s = !0) {
  T.useEffect(() => {
    const o = r.current;
    if (!o || !s) return;
    const c = [
      1,
      1,
      0,
      0
    ], u = () => {
      o.style.scale = `${c[0]} ${c[1]}`, o.style.translate = `${c[2]}px ${c[3]}px`;
    }, g = c.map((A, _) => It(A, ...Ia.release, (O) => {
      c[_] = O, u();
    }));
    let h = null;
    const v = (A, [_, O]) => {
      g.forEach((K, F) => {
        K.tune(_, O), K.set(A[F] ?? 0);
      });
    }, m = (A) => {
      if (!h) return;
      const { box: _, feel: O } = h;
      o.style.setProperty("--lg-x", `${(A.clientX - _.left) / _.width * 100}%`), o.style.setProperty("--lg-y", `${(A.clientY - _.top) / _.height * 100}%`);
      const { width: K, height: F } = _, ie = 1 + O.grow / Math.max(K, F), J = K / F, ue = (A.clientX - h.x) / J, me = A.clientY - h.y, le = Math.hypot(ue, me);
      if (!le || !h.stretches) return v([
        ie,
        ie,
        0,
        0
      ], O.press);
      const I = ue / le, Y = me / le, re = 1 - 1 / (1 + le / F / (5 * J)), V = 1 + 6 / F * re * Math.abs(Math.abs(I) - Math.abs(Y)), ge = Math.abs(I) > Math.abs(Y);
      v([
        ie * (ge ? V : 1 / V),
        ie * (ge ? 1 / V : V),
        I * 8 * re,
        Y * 8 * re
      ], O.press);
    }, b = (A) => {
      A.pointerId === h?.id && m(A);
    }, y = (A) => {
      if (A && A.pointerId !== h?.id) return;
      const _ = h?.feel ?? Ia;
      h = null, delete o.dataset.pressed, window.removeEventListener("pointermove", b), window.removeEventListener("pointerup", y), window.removeEventListener("pointercancel", y), v([
        1,
        1,
        0,
        0
      ], _.release);
    }, p = (A) => {
      !A.isPrimary || A.button !== 0 || h || o.matches(":disabled, [aria-disabled='true']") || (S(), h = {
        id: A.pointerId,
        x: A.clientX,
        y: A.clientY,
        box: o.getBoundingClientRect(),
        feel: A.pointerType === "mouse" ? Ia : c2,
        stretches: Pd(o)
      }, o.dataset.pressed = "", window.addEventListener("pointermove", b), window.addEventListener("pointerup", y), window.addEventListener("pointercancel", y), m(A));
    };
    let w = null;
    const S = () => {
      w && (clearTimeout(w.timer), delete w.at.dataset.pressed, w = null, window.removeEventListener("keyup", E), !h && (delete o.dataset.pressed, v([
        1,
        1,
        0,
        0
      ], Ia.release)));
    }, E = (A) => {
      !w || A && A.key !== w.key || (clearTimeout(w.timer), w.timer = window.setTimeout(S, Math.max(0, u2 - (performance.now() - w.since))));
    }, j = (A) => {
      if (A.repeat || w || h || A.metaKey || A.ctrlKey || A.altKey || A.key !== "Enter" && A.key !== " ") return;
      const _ = A.target.closest("button, a[href], [role='button']");
      if (!_ || !o.contains(_) || _.matches(":disabled, [aria-disabled='true']") || A.key === " " && _.tagName === "A") return;
      const O = o.getBoundingClientRect(), K = _.getBoundingClientRect();
      o.style.setProperty("--lg-x", `${(K.left + K.width / 2 - O.left) / O.width * 100}%`), o.style.setProperty("--lg-y", `${(K.top + K.height / 2 - O.top) / O.height * 100}%`), o.dataset.pressed = "", _.dataset.pressed = "";
      const F = 1 + Ia.grow / Math.max(O.width, O.height, 1);
      v([
        F,
        F,
        0,
        0
      ], Ia.press), w = {
        key: A.key,
        at: _,
        since: performance.now(),
        timer: 0
      }, window.addEventListener("keyup", E);
    }, N = () => {
      y(), S();
    };
    let D = null, k = 0;
    const G = () => {
      cancelAnimationFrame(k), D?.remove(), D = null;
    }, R = Sr((A) => {
      if (si() || h || o.matches(":disabled") || rn(o)) return A();
      const { width: _, height: O } = o.getBoundingClientRect(), K = Pd(o);
      D = uf(o), D.dataset.pressed = "", D.style.setProperty("--lg-x", "50%"), D.style.setProperty("--lg-y", "50%");
      let F = 0;
      k = requestAnimationFrame(function ie() {
        if (!D) return;
        if (F === Sm)
          return G(), A(!0);
        const J = ++F / Sm, ue = 1 + Ia.grow / Math.max(_, O, 1) * Math.min(1, 2 * J), me = K ? Math.max(0, 2 * J - 1) : 0, le = 1 + 3 / Math.max(O, 1) * me;
        D.style.scale = `${ue * le} ${ue / le}`, D.style.translate = `${4.5 * me}px 0px`, k = requestAnimationFrame(ie);
      });
    }, G, () => `press|${Ls(o)}`, o), H = new MutationObserver(() => o.matches(":disabled") || R.retry());
    H.observe(o, { attributeFilter: ["disabled"] });
    for (let A = o.closest("fieldset"); A; A = A.parentElement?.closest("fieldset") ?? null) H.observe(A, { attributeFilter: ["disabled"] });
    return o.addEventListener("pointerdown", p), o.addEventListener("keydown", j), o.addEventListener("focusout", E), window.addEventListener("blur", N), () => {
      y(), S(), R(), H.disconnect(), g.forEach((A) => A.stop()), o.removeEventListener("pointerdown", p), o.removeEventListener("keydown", j), o.removeEventListener("focusout", E), window.removeEventListener("blur", N), o.style.removeProperty("scale"), o.style.removeProperty("translate");
    };
  }, [r, s]);
}
const d2 = [
  0,
  1,
  2,
  3,
  4,
  5,
  6,
  7
], ef = /* @__PURE__ */ T.forwardRef(function({ size: s, className: o, ...c }, u) {
  return /* @__PURE__ */ d.jsx("span", {
    ref: u,
    role: "progressbar",
    "aria-label": c["aria-labelledby"] ? void 0 : "Loading",
    className: rt("lg-spinner", o),
    "data-size": s,
    ...c,
    children: d2.map((g) => /* @__PURE__ */ d.jsx("span", { "aria-hidden": !0 }, g))
  });
}), Od = (r) => parseFloat(getComputedStyle(r).width) || r.offsetWidth, we = /* @__PURE__ */ T.forwardRef(function({ icon: s, variant: o = "glass", destructive: c, tint: u, loading: g, size: h, children: v, className: m, style: b, type: y = "button", onClick: p, ...w }, S) {
  const E = T.useRef(null);
  T.useImperativeHandle(S, () => E.current), ks(E), Al(E);
  const j = s == null && v != null, [N, D] = T.useState(g ? "in" : null);
  g && N !== "in" ? D("in") : !g && N === "in" && D(j ? "out" : null), N && (s = /* @__PURE__ */ d.jsx(ef, {
    size: "sm",
    "aria-hidden": !0,
    className: "lg-button-spinner",
    "data-slide": j ? "" : void 0
  }));
  const k = T.useRef(null), G = T.useRef(""), R = T.useRef(null), H = T.useRef(null), A = [
    v,
    s,
    g,
    h,
    N
  ];
  E.current && R.current?.some((O, K) => O !== A[K]) && !E.current.hasAttribute("data-morphing") && (H.current = Od(E.current)), T.useEffect(() => {
    const O = E.current, K = () => {
      O.removeAttribute("data-morphing"), O.style.width = G.current;
    }, F = {
      spun: 1,
      goal: 0,
      spin: It(1, 600, 46, (ie) => {
        ie === F.spun ? (O.style.removeProperty("--lg-spin"), ie || D((J) => J === "out" ? null : J)) : O.style.setProperty("--lg-spin", String(Math.min(1, Math.max(0, ie))));
      }),
      width: It(0, 600, 46, (ie) => {
        ie === F.goal ? K() : O.style.width = `${ie}px`;
      })
    };
    return k.current = F, () => {
      F.spin.stop(), F.width.stop(), O.style.removeProperty("--lg-spin"), O.hasAttribute("data-morphing") && K(), k.current = null;
    };
  }, []);
  const _ = T.useRef(N);
  return xr(() => {
    const O = k.current, K = _.current;
    _.current = N, !(!O || K === N || !N) && (O.spun = N === "in" ? 1 : 0, K === null && O.spin.set(0, !0), O.spin.set(O.spun));
  }, [N]), xr(() => {
    const O = E.current, K = k.current, F = H.current, ie = R.current === null;
    if (R.current = A, H.current = null, !K || ie || F === null && !O.hasAttribute("data-morphing")) return;
    const J = O.hasAttribute("data-morphing"), ue = J ? Od(O) : F;
    J ? O.style.width = G.current : G.current = O.style.width;
    const me = O.style.getPropertyValue("--lg-spin");
    N && O.style.setProperty("--lg-spin", N === "out" ? "0" : "1");
    const le = Od(O);
    if (me ? O.style.setProperty("--lg-spin", me) : O.style.removeProperty("--lg-spin"), !le || !ue || ue === le) {
      J && (K.goal = le, K.width.set(le, !0));
      return;
    }
    O.setAttribute("data-morphing", ""), O.style.width = `${ue}px`, K.goal = le, J || K.width.set(ue, !0), K.width.set(le);
  }, [
    v,
    s,
    g,
    h,
    N
  ]), /* @__PURE__ */ d.jsxs("button", {
    ref: E,
    type: y,
    className: rt("lg-glass lg-button", m),
    "data-icon": s == null ? void 0 : v == null ? "only" : "",
    "data-variant": o === "glass" ? void 0 : o,
    "data-destructive": c ? "" : void 0,
    "data-tint": u ? "" : void 0,
    "data-size": h,
    "data-loading": g ? "" : void 0,
    "aria-busy": g || void 0,
    "aria-disabled": g || void 0,
    onClick: g ? (O) => O.preventDefault() : p,
    style: u ? {
      ...b,
      "--lg-tint": u
    } : b,
    ...w,
    children: [s, v]
  });
});
function Er(r, s, o) {
  const [c, u] = T.useState(s), g = r !== void 0, h = T.useRef(o);
  T.useEffect(() => {
    h.current = o;
  });
  const v = T.useCallback((m) => {
    g || u(m), h.current?.(m);
  }, [g]);
  return [g ? r : c, v];
}
const Ht = /* @__PURE__ */ T.forwardRef(function({ value: s, defaultValue: o = "", onValueChange: c, icon: u, trailing: g, clearable: h, size: v, className: m, style: b, ...y }, p) {
  const w = T.useRef(null), S = T.useRef(null), [E, j] = Er(s, o, c), N = T.useRef(!1);
  return T.useImperativeHandle(p, () => S.current), Al(w), /* @__PURE__ */ d.jsxs("div", {
    ref: w,
    className: rt("lg-glass lg-input", m),
    style: b,
    "data-size": v,
    onPointerDownCapture: () => N.current = !0,
    onFocus: (D) => {
      D.target === S.current && w.current?.toggleAttribute("data-focus-ring", !N.current), N.current = !1;
    },
    onBlur: (D) => {
      D.target === S.current && w.current?.removeAttribute("data-focus-ring"), N.current = !1;
    },
    onMouseDown: (D) => {
      const k = D.target;
      k === S.current || k.closest("button") || (D.preventDefault(), S.current?.focus());
    },
    children: [
      u == null ? null : /* @__PURE__ */ d.jsx("span", {
        className: "lg-input-icon",
        children: u
      }),
      /* @__PURE__ */ d.jsx("input", {
        ref: S,
        value: E,
        onChange: (D) => j(D.currentTarget.value),
        ...y
      }),
      g == null || g === !1 ? null : /* @__PURE__ */ d.jsx("span", {
        className: "lg-input-trailing",
        children: g
      }),
      (h ?? y.type === "search") && E && !y.disabled ? /* @__PURE__ */ d.jsx("button", {
        type: "button",
        className: "lg-input-clear",
        "aria-label": "Clear",
        onPointerDown: (D) => D.preventDefault(),
        onClick: () => {
          j(""), S.current?.focus();
        },
        children: /* @__PURE__ */ d.jsx("svg", {
          viewBox: "0 0 16 16",
          fill: "currentColor",
          fillRule: "evenodd",
          "aria-hidden": !0,
          children: /* @__PURE__ */ d.jsx("path", { d: "M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1ZM8.00 8.99 9.80 10.79 10.79 9.80 8.99 8.00 10.79 6.20 9.80 5.21 8.00 7.01 6.20 5.21 5.21 6.20 7.01 8.00 5.21 9.80 6.20 10.79Z" })
        })
      }) : null
    ]
  });
});
function f2({ at: r }) {
  return Al(r), /* @__PURE__ */ d.jsx("span", {
    ref: r,
    className: "lg-glass lg-menu-surface",
    "aria-hidden": !0
  });
}
function g2({ items: r, plate: s }) {
  const o = r.some((c) => c !== "separator" && c.icon != null);
  return /* @__PURE__ */ d.jsxs(d.Fragment, { children: [/* @__PURE__ */ d.jsx("span", {
    ref: s,
    className: "lg-menu-plate",
    "aria-hidden": !0
  }), r.map((c, u) => c === "separator" ? /* @__PURE__ */ d.jsx("div", {
    role: "separator",
    className: "lg-menu-separator"
  }, u) : /* @__PURE__ */ d.jsxs("button", {
    type: "button",
    role: "menuitem",
    className: "lg-menu-item",
    "data-index": u,
    "data-destructive": c.destructive ? "" : void 0,
    disabled: c.disabled,
    children: [o && /* @__PURE__ */ d.jsx("span", {
      className: "lg-menu-icon",
      "aria-hidden": !0,
      children: c.icon
    }), c.label]
  }, u))] });
}
const h2 = (r) => [...r.childNodes].filter((s) => !(s instanceof Element && s.classList.contains("lg-menu-icon"))).map((s) => s.textContent).join("").trim().toLowerCase(), p2 = 1e3, Em = (r) => Math.sign(r) * 7 * (1 - Math.exp(-Math.abs(r) * 0.12 / 7));
function m2(r, s) {
  let o = null;
  return (c) => {
    if (o === c) return;
    const u = !o;
    if (o = c, !c) {
      delete r.dataset.scrubbing, s.style.opacity = "0";
      return;
    }
    r.dataset.scrubbing = "", s.style.width = `${c.offsetWidth}px`, s.style.height = `${c.offsetHeight}px`, u && (s.style.transition = "none"), s.style.transform = `translate(${c.offsetLeft}px, ${c.offsetTop}px)`, s.style.opacity = "1", u && (s.offsetWidth, s.style.transition = "");
  };
}
function v2(r, s, o) {
  const c = () => [...r.querySelectorAll(".lg-menu-item:not(:disabled)")], u = {
    scale: 1,
    x: 0,
    y: 0
  }, g = () => {
    r.style.scale = String(u.scale), r.style.translate = `${u.x}px ${u.y}px`;
  }, h = It(1, 650, 36, (R) => {
    u.scale = R, g();
  }), v = It(0, 600, 30, (R) => {
    u.x = R, g();
  }), m = It(0, 600, 30, (R) => {
    u.y = R, g();
  });
  let b = null, y = 0, p = "", w = -1 / 0;
  const S = (R, H) => {
    const A = document.elementFromPoint(R, H)?.closest(".lg-menu-item");
    return A && !A.disabled && r.contains(A) ? A : null;
  }, E = (R) => {
    !R.isPrimary || R.button !== 0 || (b = {
      id: R.pointerId,
      x: R.clientX,
      y: R.clientY,
      stretches: Pd(r)
    }, r.setPointerCapture(R.pointerId), r.dataset.pressed = "", h.set(1 + 5 / Math.max(r.offsetWidth, r.offsetHeight, 200)), s(S(R.clientX, R.clientY)));
  }, j = (R) => {
    if (!b) {
      const H = R.pointerType === "mouse" ? S(R.clientX, R.clientY) : null;
      H && s(H);
      return;
    }
    R.pointerId === b.id && (s(S(R.clientX, R.clientY)), b.stretches && (v.set(Em(R.clientX - b.x), !0), m.set(Em(R.clientY - b.y), !0)));
  }, N = (R) => {
    if (R.pointerId !== b?.id) return;
    const H = R.type === "pointerup" ? S(R.clientX, R.clientY) : null;
    s(null), b = null, delete r.dataset.pressed, h.set(1), v.set(0), m.set(0), y = performance.now() + 500, H?.click();
  }, D = (R) => {
    !b && R.pointerType === "mouse" && s(null);
  }, k = (R) => {
    const H = R.target.closest(".lg-menu-item");
    !H || R.detail !== 0 && performance.now() < y || o.choose(Number(H.dataset.index));
  }, G = (R) => {
    if (R.key === "Escape")
      R.preventDefault(), o.close(!0);
    else if (R.key === "Tab") o.close(!1);
    else if ([
      "ArrowDown",
      "ArrowUp",
      "Home",
      "End"
    ].includes(R.key)) {
      R.preventDefault(), b || s(null);
      const H = c(), A = H.indexOf(document.activeElement);
      H[R.key === "Home" || A < 0 && R.key === "ArrowDown" ? 0 : R.key === "End" || A < 0 ? H.length - 1 : (A + (R.key === "ArrowDown" ? 1 : -1) + H.length) % H.length]?.focus();
    } else if (R.key.length === 1 && !R.ctrlKey && !R.metaKey && !R.altKey) {
      const H = performance.now();
      if (H - w > p2 && (p = ""), R.key === " " && !p) return;
      R.preventDefault(), p += R.key.toLowerCase(), w = H;
      const A = [...p].every((ie) => ie === p[0]), _ = A ? p[0] : p, O = c(), K = O.indexOf(document.activeElement) + (A ? 1 : 0), F = O.map((ie, J) => O[(K + J + O.length) % O.length]).find((ie) => h2(ie).startsWith(_));
      if (!F) return;
      b || s(null), F.focus();
    }
  };
  return r.addEventListener("pointerdown", E), r.addEventListener("pointermove", j), r.addEventListener("pointerleave", D), r.addEventListener("pointerup", N), r.addEventListener("pointercancel", N), r.addEventListener("lostpointercapture", N), r.addEventListener("click", k), r.addEventListener("keydown", G), () => {
    [
      h,
      v,
      m
    ].forEach((R) => R.stop()), r.removeEventListener("pointerdown", E), r.removeEventListener("pointermove", j), r.removeEventListener("pointerleave", D), r.removeEventListener("pointerup", N), r.removeEventListener("pointercancel", N), r.removeEventListener("lostpointercapture", N), r.removeEventListener("click", k), r.removeEventListener("keydown", G);
  };
}
const Tm = 12, Ea = 8, b2 = 500, x2 = 10, us = (r) => Math.min(1, Math.max(0, r));
T.forwardRef(function({ items: s, "aria-label": o, disabled: c = !1, onOpenChange: u, className: g, children: h, onContextMenu: v, ...m }, b) {
  const [y, p] = T.useState("closed"), [w, S] = T.useState(0), E = T.useRef(null), j = T.useRef(null), N = T.useRef(null), D = T.useRef(null), k = T.useRef(null), G = T.useRef(null), R = T.useRef({
    x: 0,
    y: 0,
    keys: !1
  }), H = T.useRef(null), A = T.useRef(-1 / 0), _ = T.useRef(null), O = T.useRef({
    items: s,
    onOpenChange: u
  }), K = y !== "closed", F = y === "ahead";
  T.useImperativeHandle(b, () => E.current, []), T.useEffect(() => {
    O.current = {
      items: s,
      onOpenChange: u
    };
  });
  const ie = (Y, re, V = !1) => {
    R.current = {
      x: Y,
      y: re,
      keys: V
    };
    const ge = !V && _.current?.isConnected ? _.current : document.activeElement;
    le.current !== "open" && (H.current = ge), _.current = null, S((Te) => Te + 1), p("open");
  }, J = y === "open", ue = T.useRef(J);
  T.useEffect(() => {
    ue.current !== J && (ue.current = J, O.current.onOpenChange?.(J));
  }, [J]);
  const me = T.useRef(null), le = T.useRef(y);
  T.useEffect(() => {
    le.current = y, !F && (me.current?.(!0), me.current = null);
  }), T.useEffect(() => Sr((Y) => {
    if (si() || le.current !== "closed" || rn(E.current)) return Y();
    me.current = Y, p("ahead");
  }, () => p((Y) => Y === "ahead" ? "closed" : Y), () => `context-menu|${O.current.items.length}|${Ls(E.current)}`, E.current), []), T.useEffect(() => {
    const Y = E.current;
    if (c) return;
    let re = 0, V = {
      x: 0,
      y: 0
    };
    const ge = () => clearTimeout(re), Te = (M) => {
      ge(), _.current = document.activeElement, !(M.pointerType !== "touch" || !M.isPrimary || j.current?.contains(M.target)) && (V = {
        x: M.clientX,
        y: M.clientY
      }, re = window.setTimeout(() => {
        A.current = performance.now(), ie(V.x, V.y);
      }, b2));
    }, xe = (M) => {
      Math.hypot(M.clientX - V.x, M.clientY - V.y) > x2 && ge();
    }, He = (M) => {
      performance.now() - A.current > 1500 || j.current?.contains(M.target) || (A.current = -1 / 0, M.preventDefault(), M.stopPropagation());
    };
    return Y.addEventListener("pointerdown", Te), Y.addEventListener("pointermove", xe), Y.addEventListener("pointerup", ge), Y.addEventListener("pointercancel", ge), Y.addEventListener("click", He, !0), () => {
      ge(), Y.removeEventListener("pointerdown", Te), Y.removeEventListener("pointermove", xe), Y.removeEventListener("pointerup", ge), Y.removeEventListener("pointercancel", ge), Y.removeEventListener("click", He, !0);
    };
  }, [c]);
  const I = (Y) => {
    if (v?.(Y), c || Y.defaultPrevented || (Y.preventDefault(), j.current?.contains(Y.target)) || performance.now() - A.current < 1e3) return;
    const re = Y.nativeEvent.pointerType;
    if (Y.button !== 2 && !Y.ctrlKey && re !== "mouse" && re !== "touch" && re !== "pen") {
      const V = document.activeElement, ge = (V && E.current.contains(V) ? V : E.current).getBoundingClientRect();
      ie(ge.left + Math.min(ge.width / 2, 24), ge.top + Math.min(ge.height / 2, 24), !0);
    } else ie(Y.clientX, Y.clientY);
  };
  return T.useEffect(() => {
    if (!K) return;
    const Y = j.current, re = N.current, V = D.current, ge = m2(Y, k.current), Te = Y.offsetWidth, xe = Y.offsetHeight, He = parseFloat(getComputedStyle(Y).borderTopLeftRadius) || 0, M = Math.min(2 * He, Te, xe);
    let W = !1, ne = 1, oe = 0;
    const he = It(0, 600, 46, (ze) => {
      const Ce = W ? us((ze / ne - 0.1) / 0.9) : 1, nt = W ? ne : oe = us(ze), ot = nt === 1, Lt = nt ** 1.45, Cl = M + (Te - M) * Lt, Jl = M + (xe - M) * Lt, ml = Math.min(1, 0.85 + 0.195 * Lt);
      Y.style.transform = Ce === 1 ? "" : `scale(${0.96 + 0.04 * Ce})`, re.style.width = ot ? "" : `${Cl}px`, re.style.height = ot ? "" : `${Jl}px`, re.style.opacity = String(us(nt / 0.08) * Ce), V.style.opacity = String(us((nt - 0.3) / 0.4) * Ce), V.style.transform = ot ? "" : `scale(${ml})`, V.style.filter = ot || nt < 0.3 ? "" : `blur(${6 * (1 - Lt)}px)`;
      const kt = Math.max(0, Te - Cl / ml), Rl = Math.max(0, xe - Jl / ml), [ci, qs] = Y.dataset.y === "end" ? [Rl, 0] : [0, Rl], [zr, ui] = Y.dataset.x === "end" ? [kt, 0] : [0, kt];
      V.style.clipPath = ot ? "" : `inset(${ci}px ${ui}px ${qs}px ${zr}px round ${He / ml}px)`, W && !Ce && p((on) => on === "leaving" ? "closed" : on);
    });
    if (he.paint(), F) {
      Y.inert = !0;
      const ze = E.current.getBoundingClientRect();
      Y.style.left = `${Math.max(0, Math.min(ze.left, innerWidth - Te))}px`, Y.style.top = `${Math.max(0, Math.min(ze.top, innerHeight - xe))}px`;
      let Ce = 0, nt = requestAnimationFrame(function ot() {
        if (Ce === Tm) return p((Lt) => Lt === "ahead" ? "closed" : Lt);
        he.set(++Ce / Tm, !0), nt = requestAnimationFrame(ot);
      });
      return () => {
        cancelAnimationFrame(nt), he.stop();
      };
    }
    if (typeof Y.showPopover == "function") {
      Y.setAttribute("popover", "manual");
      try {
        Y.showPopover();
      } catch {
        Y.removeAttribute("popover");
      }
    }
    const { x: Z, y: se, keys: P } = R.current, ce = Z + Te > innerWidth - Ea && Z - Te >= Ea, Se = se + xe > innerHeight - Ea && se - xe >= Ea;
    Y.dataset.x = ce ? "end" : "start", Y.dataset.y = Se ? "end" : "start", Y.style.transformOrigin = `${ce ? "100%" : "0"} ${Se ? "100%" : "0"}`, Y.style.left = `${Math.max(Ea, Math.min(ce ? Z - Te : Z, innerWidth - Ea - Te))}px`, Y.style.top = `${Math.max(Ea, Math.min(Se ? se - xe : se, innerHeight - Ea - xe))}px`, G.current = {
      ...he,
      set(ze, Ce) {
        ze === 0 && !W && (ne = Math.max(oe, 0.05)), W = ze === 0, W ? he.tune(900, 60) : he.tune(600, 46), he.set(ze, Ce);
      }
    }, he.set(1), (P && Y.querySelector(".lg-menu-item:not(:disabled)") || Y).focus({ preventScroll: !0 });
    const C = performance.now(), ee = (ze = !0) => {
      p((Ce) => Ce === "open" ? "leaving" : Ce), ze && H.current instanceof HTMLElement && H.current.focus({ preventScroll: !0 });
    }, de = (ze) => {
      const Ce = O.current.items[ze];
      !Ce || Ce === "separator" || (ee(), Ce.onSelect?.());
    }, Ne = v2(Y, ge, {
      choose: de,
      close: () => ee()
    }), Me = (ze) => {
      if (ze.button !== 2 || performance.now() - C < 350) return;
      const Ce = ze.target.closest(".lg-menu-item");
      Ce && !Ce.disabled && de(Number(Ce.dataset.index));
    }, at = (ze) => {
      ze.target instanceof Node && Y.contains(ze.target) || ee(!1);
    }, vt = () => ee(!1);
    return Y.addEventListener("pointerup", Me), document.addEventListener("pointerdown", at, !0), addEventListener("scroll", at, !0), addEventListener("resize", vt), addEventListener("blur", vt), () => {
      he.stop(), Ne(), G.current = null, Y.removeEventListener("pointerup", Me), document.removeEventListener("pointerdown", at, !0), removeEventListener("scroll", at, !0), removeEventListener("resize", vt), removeEventListener("blur", vt);
    };
  }, [
    K,
    F,
    w
  ]), T.useEffect(() => {
    y === "leaving" && G.current?.set(0);
  }, [y]), /* @__PURE__ */ d.jsxs("div", {
    ...m,
    ref: E,
    className: rt("lg-context-menu", g),
    onContextMenu: I,
    children: [h, K && Sy.createPortal(/* @__PURE__ */ d.jsxs("div", {
      ref: j,
      role: "menu",
      tabIndex: -1,
      "aria-label": o,
      "aria-hidden": F || void 0,
      className: "lg-menu-card lg-context-menu-card",
      "data-phase": y,
      "data-lg-extent": "",
      style: F ? void 0 : {
        left: R.current.x,
        top: R.current.y
      },
      "data-theme": E.current?.closest("[data-theme]")?.getAttribute("data-theme") ?? void 0,
      children: [/* @__PURE__ */ d.jsx(f2, { at: N }), /* @__PURE__ */ d.jsx("div", {
        ref: D,
        role: "none",
        className: "lg-menu-content",
        children: /* @__PURE__ */ d.jsx(g2, {
          items: s,
          plate: k
        })
      })]
    }, w), E.current?.closest("dialog") ?? document.body)]
  });
});
let _m = 0, Mm = () => {
};
function y2() {
  if (!_m++) {
    const r = document.documentElement, s = document.body, { overflow: o, paddingRight: c } = r.style, u = window.innerWidth - r.clientWidth, [g, h] = [window.scrollX, window.scrollY];
    r.style.overflow = "hidden", u > 0 && (r.style.paddingRight = `${parseFloat(getComputedStyle(r).paddingRight) + u}px`);
    const v = window.scrollX !== g || window.scrollY !== h;
    v && (s.scrollLeft = g, s.scrollTop = h), Mm = () => {
      r.style.overflow = o, r.style.paddingRight = c, v && window.scrollTo({
        left: g,
        top: h,
        behavior: "instant"
      });
    };
  }
  return () => {
    --_m || Mm();
  };
}
function sv(r, s, o) {
  const [c, u] = T.useState(!1), g = T.useRef(null), h = T.useRef(s);
  h.current = s, T.useEffect(() => Sr((m) => {
    const b = r.current.parentElement;
    if (si() || h.current || !b || rn(b)) return m();
    g.current = m, u(!0);
  }, () => {
    g.current = null, u(!1);
  }, () => `${o}|${r.current.className}|${r.current.closest("[data-theme]")?.dataset.theme ?? ""}`, r.current?.parentElement), [r, o]), T.useEffect(() => {
    !s || !g.current || (g.current(), g.current = null, u(!1));
  }, [s]);
  const v = T.useCallback(() => {
    u(!1), g.current?.(!0), g.current = null;
  }, []);
  return [c && !s, v];
}
function w2(r) {
  return r.dataset.ahead = "", r.inert = !0, r.setAttribute("aria-hidden", "true"), () => {
    delete r.dataset.ahead, r.inert = !1, r.removeAttribute("aria-hidden");
  };
}
function js({ dialog: r, latest: s, ahead: o, open: c, className: u, children: g }) {
  const h = T.useRef(null), v = T.useRef(null), m = T.useRef(null);
  return T.useLayoutEffect(() => {
    const b = h.current.closest("dialog");
    !o && !b.open && b.toggleAttribute("data-over", b.ownerDocument.querySelector("dialog.lg-dialog[open]") != null);
  }, []), Al(h), T.useEffect(() => {
    const b = r.current, y = h.current, p = v.current;
    !o && !b.open && b.showModal();
    let w = !1, S = !1;
    const E = It(0, 520, 42, (G) => {
      const R = Math.min(1, Math.max(0, G));
      y.style.opacity = String(Math.min(1, R / 0.6)), y.style.transform = G === 1 ? "" : `scale(${0.92 + 0.08 * G})`, p.style.opacity = String(R), w && G < 0.02 && !S && (S = !0, b.open && b.close(), s.current.left());
    });
    if (o) {
      const G = w2(b);
      let R = 0, H = requestAnimationFrame(function A() {
        if (R === 20) return s.current.drawn();
        E.set(++R / 20, !0), H = requestAnimationFrame(A);
      });
      return () => {
        cancelAnimationFrame(H), E.stop(), G();
      };
    }
    const j = y2();
    m.current = (G) => {
      w = !G, w ? E.tune(900, 60) : E.tune(520, 42), E.set(G ? 1 : 0);
    }, E.paint(), m.current(s.current.open);
    const N = (G) => {
      G.preventDefault(), s.current.dismissible && s.current.open && s.current.ask(!1);
    }, D = () => {
      S || b.open || (S = !0, s.current.open && s.current.ask(!1), s.current.left());
    }, k = () => s.current.dismissible && s.current.open && s.current.ask(!1);
    return b.addEventListener("cancel", N), b.addEventListener("close", D), p.addEventListener("click", k), () => {
      m.current = null, S = !0, E.stop(), b.removeEventListener("cancel", N), b.removeEventListener("close", D), p.removeEventListener("click", k), j(), b.open && b.close();
    };
  }, [
    r,
    s,
    o
  ]), T.useEffect(() => m.current?.(c), [c]), /* @__PURE__ */ d.jsxs(d.Fragment, { children: [/* @__PURE__ */ d.jsx("div", {
    ref: v,
    className: "lg-dialog-scrim"
  }), /* @__PURE__ */ d.jsx("div", {
    ref: h,
    className: rt("lg-glass lg-dialog-card", u),
    children: g
  })] });
}
const Ss = /* @__PURE__ */ T.forwardRef(function({ open: s, defaultOpen: o = !1, onOpenChange: c, title: u, description: g, actions: h, dismissible: v = !0, children: m, className: b, ...y }, p) {
  const w = T.useRef(null);
  T.useImperativeHandle(p, () => w.current);
  const S = T.useId(), [E, j] = T.useState(o), N = s ?? E, [D, k] = T.useState(N);
  N && !D && k(!0);
  const [G, R] = sv(w, D, "dialog"), H = T.useRef(null);
  return H.current = {
    open: N,
    dismissible: v,
    ask(A) {
      s === void 0 && j(A), c?.(A);
    },
    left: () => k(!1),
    drawn: R
  }, /* @__PURE__ */ d.jsxs("dialog", {
    ref: w,
    role: v ? void 0 : "alertdialog",
    "aria-labelledby": u == null ? void 0 : `${S}-title`,
    "aria-describedby": g == null ? void 0 : `${S}-description`,
    className: rt("lg-dialog", b),
    ...y,
    children: [G && /* @__PURE__ */ d.jsx(js, {
      dialog: w,
      latest: H,
      ahead: !0,
      open: !1,
      children: null
    }, "ahead"), D && /* @__PURE__ */ d.jsxs(js, {
      dialog: w,
      latest: H,
      ahead: !1,
      open: N,
      children: [
        u != null && /* @__PURE__ */ d.jsx("h2", {
          id: `${S}-title`,
          className: "lg-dialog-title",
          children: u
        }),
        g != null && /* @__PURE__ */ d.jsx("p", {
          id: `${S}-description`,
          className: "lg-dialog-description",
          children: g
        }),
        m,
        h != null && /* @__PURE__ */ d.jsx("div", {
          className: "lg-dialog-actions",
          children: h
        })
      ]
    }, "shown")]
  });
}), hf = /* @__PURE__ */ T.forwardRef(function({ variant: s, interactive: o = !1, tint: c, className: u, style: g, ...h }, v) {
  const m = T.useRef(null);
  return T.useImperativeHandle(v, () => m.current), ks(m, o), Al(m), /* @__PURE__ */ d.jsx("div", {
    ref: m,
    className: rt("lg-glass", u),
    "data-variant": s,
    "data-interactive": o ? "" : void 0,
    "data-tint": c ? "" : void 0,
    style: c ? {
      ...g,
      "--lg-tint": c
    } : g,
    ...h
  });
}), zm = 24, S2 = 0.25, E2 = 12, Nm = [
  [0.15, 1],
  [0.34, 0.8],
  [0.6, 0.6],
  [1, 0.4]
], jm = /* @__PURE__ */ new Map();
function T2(r, s = !1) {
  const o = s ? -r : r;
  let c = jm.get(o);
  if (c === void 0) {
    const u = document.createElement("canvas");
    u.width = 1, u.height = 64;
    const g = u.getContext("2d");
    if (!g) return "";
    const h = s ? g.createLinearGradient(0, u.height, 0, 0) : g.createLinearGradient(0, 0, 0, u.height);
    h.addColorStop(Math.max(0, r - 0.4), "#000"), h.addColorStop(r, "transparent"), g.fillStyle = h, g.fillRect(0, 0, 1, u.height), c = u.toDataURL(), jm.set(o, c);
  }
  return c;
}
let _2 = 0;
function M2(r, s = !1) {
  const o = Re("filter", {
    id: r,
    x: 0,
    y: 0,
    width: "100%",
    height: "100%",
    "color-interpolation-filters": "sRGB"
  }), c = (h, v) => {
    const m = v ? "foot" : "", b = [], y = [], p = (S, E) => {
      const j = Re(S, {
        x: 0,
        y: 0,
        ...E
      });
      return b.push(j), j;
    };
    let w = "SourceGraphic";
    return Nm.forEach(([, S], E) => {
      const j = p("feGaussianBlur", {
        in: "SourceGraphic",
        stdDeviation: 0,
        result: `${m}blurred${E}`
      });
      y.push(j), o.append(p("feImage", {
        href: T2(S, v),
        preserveAspectRatio: "none",
        result: `${m}ramp${E}`
      }), j, p("feComposite", {
        in: `${m}blurred${E}`,
        in2: `${m}ramp${E}`,
        operator: "in",
        result: `${m}more${E}`
      }), p("feComposite", {
        in: w,
        in2: `${m}ramp${E}`,
        operator: "out",
        result: `${m}less${E}`
      }), p("feComposite", {
        in: `${m}more${E}`,
        in2: `${m}less${E}`,
        operator: "arithmetic",
        k1: 0,
        k2: 1,
        k3: 1,
        k4: 0,
        result: `${m}soft${E}`
      })), w = `${m}soft${E}`;
    }), o.append(p("feFlood", {
      "flood-color": "#000",
      result: `${m}band`
    }), Re("feComposite", {
      in: h,
      in2: `${m}band`,
      operator: "out",
      result: `${m}sharp`
    }), Re("feComposite", {
      in: w,
      in2: `${m}sharp`,
      operator: "arithmetic",
      k1: 0,
      k2: 1,
      k3: 1,
      k4: 0,
      result: `${m}done`
    })), (S, E, j) => {
      for (const D of b)
        D.setAttribute("y", String(j)), D.setAttribute("width", String(E)), D.setAttribute("height", String(S));
      const N = Math.min(E2, S * S2);
      y.forEach((D, k) => D.setAttribute("stdDeviation", String(Math.round(N * Nm[k][0] * 100) / 100)));
    };
  }, u = c("SourceGraphic", !1), g = s ? c("done", !0) : void 0;
  return {
    filter: o,
    fit(h, v, m = 0, b = 0) {
      u(h, v, 0), g?.(m, v, Math.max(0, b - m));
    }
  };
}
function cv({ view: r, bar: s = !1, foot: o = !1 }) {
  return T.useEffect(() => {
    const c = r.current, u = c?.parentElement, g = u?.querySelector(":scope > .lg-scroll-edge"), h = o ? u?.querySelector(":scope > .lg-scroll-edge[data-foot]") : null, v = u?.querySelector(":scope > .lg-scroller"), m = v?.firstElementChild;
    if (!c || !u || !g || !v || !m) return;
    const b = Us() ? void 0 : M2(`lg-scroll-${++_2}`, o);
    b && wr().append(b.filter);
    let y = "", p = "", w = "", S = 0, E = 1;
    const j = () => {
      const _ = c.scrollTop / E;
      Math.abs(v.scrollTop - _) >= 1 && (v.scrollTop = _);
    }, N = () => {
      const _ = v.scrollTop * E;
      Math.abs(c.scrollTop - _) > E + 0.5 && (c.scrollTop = _);
    }, D = () => {
      const _ = c.scrollTop, O = String(b ? _ >= 1 : Math.round(Math.min(1, Math.max(0, _ / zm)) * 100) / 100);
      if (O !== p && (p = O, b || u.style.setProperty("--lg-edge-top", O), _ >= 1 || !b && _ > 0 ? u.dataset.under = "" : delete u.dataset.under), h && !b) {
        const K = S - _, F = String(Math.round(Math.min(1, Math.max(0, K / zm)) * 100) / 100);
        F !== w && (w = F, u.style.setProperty("--lg-edge-bottom", F), K > 0 ? u.dataset.over = "" : delete u.dataset.over);
      }
      j();
    }, k = () => {
      const _ = c.scrollHeight > c.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(c).overflowY), O = _ && parseFloat(getComputedStyle(g).height) || 0, K = _ && h && parseFloat(getComputedStyle(h).height) || 0, F = u.clientWidth, ie = _ ? `${O} ${K} ${F} ${c.scrollHeight} ${c.clientHeight}` : "";
      if (ie !== y) {
        if (y = ie, _) {
          const J = b ? "filter" : "backdrop";
          u.dataset.soften !== J && (u.dataset.soften = J);
          const ue = `${v.offsetWidth - v.clientWidth}px`;
          u.style.getPropertyValue("--lg-scroll-gutter") !== ue && u.style.setProperty("--lg-scroll-gutter", ue);
          const me = `${v.clientHeight * c.scrollHeight / c.clientHeight}px`;
          m.style.height !== me && (m.style.height = me), E = (c.scrollHeight - c.clientHeight) / (v.scrollHeight - v.clientHeight || 1) || 1, S = c.scrollHeight - c.clientHeight, w = "", D();
        } else delete u.dataset.soften;
        b && (O > 0 ? (b.fit(O, F, K, u.clientHeight), u.style.filter = `url(#${b.filter.id})`) : u.style.removeProperty("filter"));
      }
    };
    k(), D(), c.addEventListener("scroll", D, { passive: !0 }), v.addEventListener("scroll", N, { passive: !0 });
    const G = typeof ResizeObserver > "u" ? void 0 : new ResizeObserver(k), R = () => {
      if (G) {
        G.disconnect(), G.observe(c);
        for (const _ of c.children) G.observe(_);
      }
    };
    R();
    const H = G && typeof MutationObserver < "u" ? new MutationObserver(R) : void 0;
    H?.observe(c, { childList: !0 });
    const A = typeof MutationObserver < "u" ? new MutationObserver(k) : void 0;
    return u.parentElement && A?.observe(u.parentElement, {
      attributes: !0,
      attributeFilter: ["data-top"]
    }), () => {
      c.removeEventListener("scroll", D), v.removeEventListener("scroll", N), G?.disconnect(), H?.disconnect(), A?.disconnect(), b?.filter.remove(), u.style.removeProperty("--lg-edge-top"), u.style.removeProperty("--lg-edge-bottom"), u.style.removeProperty("--lg-scroll-gutter"), u.style.removeProperty("filter"), delete u.dataset.soften, delete u.dataset.under, delete u.dataset.over;
    };
  }, [
    r,
    s,
    o
  ]), /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
    /* @__PURE__ */ d.jsxs("div", {
      className: "lg-scroll-edge",
      "data-bar": s ? "" : void 0,
      "aria-hidden": "true",
      children: [
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {})
      ]
    }),
    o ? /* @__PURE__ */ d.jsxs("div", {
      className: "lg-scroll-edge",
      "data-foot": "",
      "aria-hidden": "true",
      children: [
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {}),
        /* @__PURE__ */ d.jsx("i", {})
      ]
    }) : null,
    /* @__PURE__ */ d.jsx("div", {
      className: "lg-scroller",
      "aria-hidden": "true",
      tabIndex: -1,
      children: /* @__PURE__ */ d.jsx("i", {})
    })
  ] });
}
const uv = /* @__PURE__ */ T.createContext(null);
function pf(r) {
  const s = T.useContext(uv);
  if (!s) throw new Error(`${r} must be inside a Modal`);
  return s;
}
const ur = /* @__PURE__ */ T.forwardRef(function({ className: s, ...o }, c) {
  return /* @__PURE__ */ d.jsx("div", {
    ref: c,
    className: rt("lg-sheet-bar lg-modal-bar", s),
    ...o
  });
}), Dd = /* @__PURE__ */ T.forwardRef(function({ className: s, ...o }, c) {
  const u = pf("ModalTitle");
  return /* @__PURE__ */ d.jsx("h2", {
    ref: c,
    id: u.title,
    className: rt("lg-sheet-title", s),
    ...o
  });
}), Am = /* @__PURE__ */ T.forwardRef(function({ className: s, ...o }, c) {
  return /* @__PURE__ */ d.jsx("div", {
    ref: c,
    className: rt("lg-sheet-action", s),
    ...o
  });
}), Cm = /* @__PURE__ */ T.forwardRef(function({ className: s, children: o, icon: c, onClick: u, ...g }, h) {
  const v = pf("ModalClose"), m = o == null && c == null;
  return /* @__PURE__ */ d.jsx(we, {
    ref: h,
    className: rt(m && "lg-sheet-close", s),
    "aria-label": m ? "Close" : void 0,
    icon: m ? /* @__PURE__ */ d.jsx("svg", {
      viewBox: "0 0 16 16",
      width: "16",
      height: "16",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: "1.75",
      strokeLinecap: "round",
      "aria-hidden": "true",
      children: /* @__PURE__ */ d.jsx("path", { d: "M3.5 3.5l9 9M12.5 3.5l-9 9" })
    }) : c,
    onClick: (b) => {
      u?.(b), b.defaultPrevented || v.close();
    },
    ...g,
    children: o
  });
}), Ud = /* @__PURE__ */ T.forwardRef(function({ className: s, ...o }, c) {
  const u = pf("ModalBody");
  return T.useImperativeHandle(c, () => u.body.current), /* @__PURE__ */ d.jsxs("div", {
    className: "lg-scroll lg-modal-scroll",
    children: [/* @__PURE__ */ d.jsx("div", {
      ref: u.body,
      className: rt("lg-modal-body", s),
      ...o
    }), /* @__PURE__ */ d.jsx(cv, {
      view: u.body,
      bar: u.bar
    })]
  });
}), ds = /* @__PURE__ */ T.forwardRef(function({ className: s, ...o }, c) {
  return /* @__PURE__ */ d.jsx("div", {
    ref: c,
    className: rt("lg-modal-footer", s),
    ...o
  });
}), Pa = (r, s) => T.isValidElement(r) && r.type === s, oi = /* @__PURE__ */ Object.assign(T.forwardRef(function({ open: s, defaultOpen: o = !1, onOpenChange: c, title: u, closeButton: g = !0, action: h, footer: v, dismissible: m = !0, size: b, children: y, className: p, ...w }, S) {
  const E = T.useRef(null), j = T.useRef(null);
  T.useImperativeHandle(S, () => E.current);
  const N = T.useId(), [D, k] = T.useState(o), G = s ?? D, [R, H] = T.useState(G);
  G && !R && H(!0);
  const [A, _] = sv(E, R, "modal"), O = T.useRef(null);
  O.current = {
    open: G,
    dismissible: m,
    ask(le) {
      s === void 0 && k(le), c?.(le);
    },
    left: () => H(!1),
    drawn: _
  };
  const K = T.Children.toArray(y), F = K.find((le) => Pa(le, ur)) ?? (u != null || g || h != null ? /* @__PURE__ */ d.jsxs(ur, { children: [
    u != null && /* @__PURE__ */ d.jsx(Dd, { children: u }),
    g && /* @__PURE__ */ d.jsx(Cm, { "data-side": h != null ? "near" : "far" }),
    h != null && /* @__PURE__ */ d.jsx(Am, { children: h })
  ] }) : null), ie = K.find((le) => Pa(le, ds)) ?? (v != null ? /* @__PURE__ */ d.jsx(ds, { children: v }) : null), J = K.find((le) => Pa(le, Ud)) ?? /* @__PURE__ */ d.jsx(Ud, { children: K.filter((le) => !Pa(le, ur) && !Pa(le, ds)) }), ue = Pa(F, ur) && T.Children.toArray(F.props.children).some((le) => Pa(le, Dd)), me = {
    title: `${N}-title`,
    body: j,
    bar: F != null,
    close: () => O.current.open && O.current.ask(!1)
  };
  return /* @__PURE__ */ d.jsxs("dialog", {
    ref: E,
    "aria-labelledby": !ue || w["aria-label"] != null ? void 0 : me.title,
    className: rt("lg-dialog lg-modal", p),
    "data-size": b,
    ...w,
    children: [A && /* @__PURE__ */ d.jsx(js, {
      dialog: E,
      latest: O,
      ahead: !0,
      open: !1,
      className: "lg-modal-card",
      children: /* @__PURE__ */ d.jsx("span", {
        className: "lg-ahead-thumb",
        "aria-hidden": "true"
      })
    }, "ahead"), R && /* @__PURE__ */ d.jsx(js, {
      dialog: E,
      latest: O,
      ahead: !1,
      open: G,
      className: "lg-modal-card",
      children: /* @__PURE__ */ d.jsxs(uv.Provider, {
        value: me,
        children: [
          J,
          ie,
          F
        ]
      })
    }, "shown")]
  });
}), {
  Header: ur,
  Title: Dd,
  Action: Am,
  Close: Cm,
  Body: Ud,
  Footer: ds
});
T.forwardRef(function({ bar: s, foot: o, className: c, style: u, children: g, ...h }, v) {
  const m = T.useRef(null);
  T.useImperativeHandle(v, () => m.current, []);
  const b = (p) => typeof p == "number" ? `${p}px` : p, y = {
    ...s == null ? void 0 : { "--lg-edge-top-size": b(s) },
    ...o == null ? void 0 : { "--lg-edge-bottom-size": b(o) }
  };
  return /* @__PURE__ */ d.jsxs("div", {
    className: rt("lg-scroll lg-scroll-area", c),
    "data-bar": s == null ? void 0 : "",
    "data-foot": o == null ? void 0 : "",
    style: {
      ...y,
      ...u
    },
    children: [/* @__PURE__ */ d.jsx("div", {
      ...h,
      ref: m,
      className: "lg-scroll-view",
      children: g
    }), /* @__PURE__ */ d.jsx(cv, {
      view: m,
      bar: s != null,
      foot: o != null
    })]
  });
});
const tf = (r, s) => s || performance.now() - r >= 150, en = (r, s, o) => Math.min(o, Math.max(s, r)), z2 = [
  "ArrowLeft",
  "ArrowRight",
  "Home",
  "End"
], dr = [
  1024,
  58.9,
  676,
  47.8
], Hd = 0.5, N2 = [
  2500,
  94,
  576,
  44.2
], j2 = {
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
function dv({ bar: r, glass: s, thumb: o, labels: c, lensed: u, lens: g, tint: h, row: v }, m, b, y, p = !0) {
  const w = [...c.querySelectorAll(".lg-tab")];
  let S = 0, E = 0, j = 0, N = 0, D = 0, k = 16, G = 12, R = -1, H = !1, A = 0, _ = null;
  const O = {
    x: 0,
    lift: 0
  }, K = Hs(g, u, m, c), F = b && ai() ? Wy(g, m) : null;
  let ie = !1;
  const J = () => r.toggleAttribute("data-away", R < 0 || Math.abs(O.x - R * S) > 0.5), ue = () => {
    const C = getComputedStyle(r);
    D = parseFloat(C.paddingLeft) || 0, S = (r.clientWidth - D - (parseFloat(C.paddingRight) || 0)) / w.length, N = parseFloat(C.getPropertyValue("--lg-thumb-inset")) || 0, E = S - 2 * N, j = g.offsetHeight, k = parseFloat(C.getPropertyValue("--lg-lens-grow-x")) || 0, G = parseFloat(C.getPropertyValue("--lg-lens-grow-y")) || 0;
  }, me = () => {
    const { x: C, lift: ee } = O, de = 1 + k / E * ee, Ne = 1 + G / j * ee, Me = `translateX(${C}px) scale(${de}, ${Ne})`;
    g.style.transform = h.style.transform = Me, o && (o.style.transform = Me), g.style.setProperty("--lg-lift", String(en(ee, 0, 1))), g.style.setProperty("--lg-lift-y", String(Ne)), v.style.transform = `scale(${1 / de}, ${1 / Ne}) translate(${-C + (de - 1) * (N + E / 2)}px, ${(Ne - 1) * (N + j / 2)}px)`, !_ && ee < 0.01 && delete r.dataset.refracting, J(), ee > 0.01 !== ie && (ie = ee > 0.01, r.toggleAttribute("data-lensing", ie), K.setActive(ie));
    const at = en(ee, 0, 1), vt = en((ee - Hd) / 0.5, 0, 1);
    g.style.setProperty("--lg-rest", String(en(1 - ee / Hd, 0, 1))), g.style.setProperty("--lg-under", String(vt)), r.toggleAttribute("data-under", ee > Hd), K.update(at), F?.update(vt);
  }, le = It(0, dr[0], dr[1], (C) => {
    O.x = C, me();
  }), I = It(0, dr[2], dr[3], (C) => {
    O.lift = C, me();
  }), Y = (C, ee, de = !1) => {
    const [Ne, Me, at, vt] = _ ? N2 : dr;
    le.tune(Ne, Me), I.tune(at, vt), le.set(C, de), I.set(ee ? 1 : 0, de);
  }, re = (C = !1) => {
    if (J(), _) return;
    const ee = R >= 0;
    ee ? delete r.dataset.hidden : r.dataset.hidden = "", ee && Y(R * S, !1, C || !H), H = ee;
  }, V = (C) => en(_.anchor + (C.clientX - _.x) / _.scale, 0, S * (w.length - 1)), ge = (C, ee, de) => {
    const Ne = (C.clientX - ee.left) / de;
    s.style.setProperty("--lg-x", `${en(Ne / (ee.width / de) * 100, 0, 100)}%`), g.style.setProperty("--lg-x", `${en((Ne - D - N - O.x) / E * 100, 0, 100)}%`);
  }, Te = () => {
    const C = _;
    return _ = null, delete r.dataset.lifted, delete g.dataset.pressed, C && r.hasPointerCapture(C.id) && r.releasePointerCapture(C.id), C;
  };
  let xe = !1;
  const He = () => {
    ue(), r.toggleAttribute("data-light", parseFloat(getComputedStyle(g).getPropertyValue("--lg-lens-shine")) < 0), F?.refit();
  }, M = (C) => {
    const ee = C.target.closest(".lg-tab");
    if (!C.isPrimary || C.button !== 0 || _ || !ee || C.metaKey || C.ctrlKey || C.shiftKey || C.altKey) return;
    cancelAnimationFrame(A), A = 0, He();
    const de = r.getBoundingClientRect();
    _ = {
      id: C.pointerId,
      x: C.clientX,
      anchor: w.indexOf(ee) * S,
      moved: !1,
      box: de,
      scale: r.offsetWidth && de.width ? de.width / r.offsetWidth : 1,
      at: performance.now()
    }, xe = !1, r.dataset.lifted = "", r.dataset.refracting = "", delete r.dataset.hidden, g.dataset.pressed = "", ge(C, de, _.scale), Y(_.anchor, !0, !H), H = !0;
  }, W = (C) => {
    C.pointerId === _?.id && (!_.moved && Math.abs(C.clientX - _.x) > 6 && (_.moved = !0, r.setPointerCapture(C.pointerId)), _.moved && Y(V(C), !0), ge(C, _.box, _.scale));
  }, ne = (C) => {
    if (C.pointerId !== _?.id || C.type === "lostpointercapture" && C.target !== r) return;
    const ee = Math.round(V(C) / S), { moved: de, box: Ne } = Te(), Me = C.clientY >= Ne.top - 24 && C.clientY <= Ne.bottom + 24;
    C.type === "pointerup" && (de || Me) ? (xe = !0, A = requestAnimationFrame(() => {
      A = 0, re();
    }), w[ee]?.click()) : (xe = de, re());
  }, oe = (C) => {
    _ && C.cancelable && tf(_.at, _.moved) && C.preventDefault();
  }, he = (C) => {
    if (C.isTrusted && xe && C.detail !== 0) {
      xe = !1, C.preventDefault();
      return;
    }
    const ee = C.target.closest(".lg-tab");
    if (!ee || C.metaKey || C.ctrlKey || C.shiftKey || C.altKey) return;
    const de = w.indexOf(ee);
    ee instanceof HTMLAnchorElement && (R = de, re()), y(de);
  }, Z = (C) => {
    const ee = C.target.closest(".lg-tab");
    if (!ee || ee instanceof HTMLAnchorElement || !z2.includes(C.key)) return;
    C.preventDefault();
    const de = w.indexOf(ee), Ne = C.key === "Home" ? 0 : C.key === "End" ? w.length - 1 : (de + (C.key === "ArrowRight" ? 1 : w.length - 1)) % w.length;
    y(Ne), w[Ne]?.focus();
  }, se = () => {
    cancelAnimationFrame(A), A = 0, Te(), re(!0);
  }, P = () => {
    document.hidden && se();
  }, ce = new ResizeObserver(() => {
    ue(), _ || re(!0);
  });
  ue(), r.dataset.ready = "", r.addEventListener("pointerdown", M), window.addEventListener("pointermove", W), window.addEventListener("pointerup", ne), window.addEventListener("pointercancel", ne), r.addEventListener("lostpointercapture", ne), r.addEventListener("touchmove", oe, { passive: !1 }), r.addEventListener("click", he, !0), r.addEventListener("keydown", Z), document.addEventListener("visibilitychange", P), window.addEventListener("blur", se), ce.observe(r);
  const Se = p ? C2(r, m, b, () => _ ? -1 : R) : () => {
  };
  return {
    setActive(C) {
      cancelAnimationFrame(A), A = 0, R = C, re();
    },
    hold(C) {
      He(), r.dataset.lifted = r.dataset.refracting = g.dataset.pressed = "", le.set((R + (R ? -C : C) / 2) * S, !0), I.set(C, !0);
    },
    destroy() {
      Se(), cancelAnimationFrame(A), le.stop(), I.stop(), K.destroy(), F?.destroy(), ce.disconnect();
      for (const C of [
        "ready",
        "hidden",
        "lifted",
        "refracting",
        "lensing",
        "away",
        "light",
        "under"
      ]) delete r.dataset[C];
      r.removeEventListener("pointerdown", M), window.removeEventListener("pointermove", W), window.removeEventListener("pointerup", ne), window.removeEventListener("pointercancel", ne), r.removeEventListener("lostpointercapture", ne), r.removeEventListener("touchmove", oe), r.removeEventListener("click", he, !0), r.removeEventListener("keydown", Z), document.removeEventListener("visibilitychange", P), window.removeEventListener("blur", se);
    }
  };
}
const Rm = 20;
function C2(r, s, o, c) {
  let u = null, g = null, h = () => {
  }, v = 0;
  const m = () => {
    cancelAnimationFrame(v), h(), g?.destroy(), u?.remove(), g = u = null;
  };
  return Sr((y) => {
    const p = c();
    if (si() || p < 0 || rn(r)) return y();
    u = uf(r);
    const w = (E) => u.querySelector(E);
    h = ov(w(".lg-tab-lens"), o === !1), g = dv({
      bar: u,
      glass: w(".lg-tab-bar-glass"),
      thumb: w(".lg-segmented-thumb"),
      labels: w(".lg-tab-labels"),
      lensed: w(".lg-tab-lensed"),
      lens: w(".lg-tab-lens"),
      tint: w(".lg-tab-tint"),
      row: w(".lg-tab-row")
    }, s, o, () => {
    }, !1), g.setActive(p);
    let S = 0;
    v = requestAnimationFrame(function E() {
      if (S === Rm)
        return m(), y(!0);
      g.hold(++S / Rm), v = requestAnimationFrame(E);
    });
  }, m, () => Ls(r, r.querySelector(".lg-tab-lens") ?? r), r);
}
function fs(r) {
  return r.icon === void 0 ? /* @__PURE__ */ d.jsx("span", {
    className: "lg-tab-text",
    children: r.label
  }) : /* @__PURE__ */ d.jsxs(d.Fragment, { children: [/* @__PURE__ */ d.jsx("span", {
    className: "lg-tab-icon",
    "aria-hidden": !0,
    children: r.icon
  }), /* @__PURE__ */ d.jsx("span", {
    className: "lg-tab-label",
    children: r.label
  })] });
}
const R2 = /* @__PURE__ */ T.forwardRef(function({ kind: s, items: o, value: c, defaultValue: u = null, onValueChange: g, link: h = "a", className: v, style: m, ...b }, y) {
  const p = s === "segmented", w = T.useRef(null);
  T.useImperativeHandle(y, () => w.current);
  const S = T.useRef(null), E = T.useRef(null), j = T.useRef(null), N = T.useRef(null), D = T.useRef(null), k = T.useRef(null), G = T.useRef(null), R = T.useRef(null), [H, A] = Er(c, u, g), _ = o.findIndex((J) => J.value === H), O = T.useRef({
    items: o,
    selected: _,
    setValue: A
  }), K = o.map((J) => J.value).join(`
`), F = !p && o.every((J) => J.href !== void 0), ie = !p && o.some((J) => J.icon !== void 0);
  return Al(S), Al(D, !0, p), T.useEffect(() => {
    O.current = {
      items: o,
      selected: _,
      setValue: A
    };
  }), T.useEffect(() => {
    const J = dv({
      bar: w.current,
      glass: S.current,
      thumb: E.current,
      labels: j.current,
      lensed: N.current,
      lens: D.current,
      tint: k.current,
      row: G.current
    }, p ? A2 : j2, !p, (ue) => {
      const me = O.current.items[ue];
      me && O.current.setValue(me.value);
    });
    return J.setActive(O.current.selected), R.current = J, () => {
      J.destroy(), R.current = null;
    };
  }, [K, p]), xr(() => {
    R.current?.setActive(_);
  }, [_]), /* @__PURE__ */ d.jsxs("div", {
    ref: w,
    role: p ? "radiogroup" : F ? "navigation" : "tablist",
    "data-icons": ie ? "" : void 0,
    className: rt(p ? "lg-segmented" : "lg-tab-bar", v),
    style: {
      ...m,
      "--lg-index": Math.max(_, 0),
      "--lg-tabs": o.length
    },
    ...b,
    children: [
      /* @__PURE__ */ d.jsx("span", {
        ref: S,
        className: "lg-glass lg-tab-bar-glass",
        "aria-hidden": !0
      }),
      p && /* @__PURE__ */ d.jsx("span", {
        ref: E,
        className: "lg-segmented-thumb",
        "aria-hidden": !0
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: j,
        className: "lg-tab-labels",
        role: "none",
        children: o.map((J, ue) => J.href !== void 0 ? /* @__PURE__ */ d.jsx(h, {
          href: J.href,
          className: "lg-tab",
          "data-selected": ue === _ ? "" : void 0,
          "aria-current": ue === _ ? "page" : void 0,
          draggable: !1,
          children: /* @__PURE__ */ d.jsx("span", {
            className: "lg-tab-face",
            children: fs(J)
          })
        }, J.value) : /* @__PURE__ */ d.jsx("button", {
          type: "button",
          role: p ? "radio" : "tab",
          className: "lg-tab",
          "data-selected": ue === _ ? "" : void 0,
          "aria-selected": p ? void 0 : ue === _,
          "aria-checked": p ? ue === _ : void 0,
          tabIndex: ue === _ || _ < 0 && ue === 0 ? 0 : -1,
          children: /* @__PURE__ */ d.jsx("span", {
            className: "lg-tab-face",
            children: fs(J)
          })
        }, J.value))
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: N,
        className: "lg-tab-labels lg-tab-lensed",
        "aria-hidden": !0,
        children: o.map((J, ue) => /* @__PURE__ */ d.jsx("span", {
          className: "lg-tab-copy",
          "data-selected": ue === _ ? "" : void 0,
          children: fs(J)
        }, J.value))
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: k,
        className: "lg-tab-tint",
        "aria-hidden": !0,
        children: /* @__PURE__ */ d.jsx("span", {
          ref: G,
          className: "lg-tab-row",
          children: o.map((J) => /* @__PURE__ */ d.jsx("span", {
            className: "lg-tab-copy",
            children: fs(J)
          }, J.value))
        })
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: D,
        className: "lg-glass lg-tab-lens",
        "aria-hidden": !0,
        children: /* @__PURE__ */ d.jsx("span", { className: "lg-tab-rim" })
      })
    ]
  });
}), O2 = /* @__PURE__ */ T.forwardRef(function({ size: s, ...o }, c) {
  return /* @__PURE__ */ d.jsx(R2, {
    ref: c,
    kind: "segmented",
    "data-size": s,
    ...o
  });
}), Na = /* @__PURE__ */ T.forwardRef(function({ items: s, value: o, defaultValue: c, onValueChange: u, size: g, className: h, style: v, ...m }, b) {
  const y = T.useRef(null), p = T.useRef(null);
  T.useImperativeHandle(b, () => p.current), Al(y);
  const w = c ?? s[0]?.value ?? "", [S, E] = Er(o, w, u), j = T.useRef({
    value: S,
    initial: w,
    setValue: E
  });
  return j.current = {
    value: S,
    initial: w,
    setValue: E
  }, T.useEffect(() => {
    const N = p.current, D = N.form;
    if (!D) return;
    const k = () => setTimeout(() => {
      const { value: G, initial: R, setValue: H } = j.current;
      G !== R && H(R), N.value = R;
    });
    return D.addEventListener("reset", k), () => D.removeEventListener("reset", k);
  }, []), /* @__PURE__ */ d.jsxs("span", {
    ref: y,
    className: rt("lg-glass lg-select", h),
    style: v,
    "data-disabled": m.disabled ? "" : void 0,
    "data-size": g,
    children: [/* @__PURE__ */ d.jsx("select", {
      ref: p,
      value: S,
      onChange: (N) => E(N.target.value),
      ...m,
      children: s.map((N) => /* @__PURE__ */ d.jsx("option", {
        value: N.value,
        disabled: N.disabled,
        children: N.label
      }, N.value))
    }), /* @__PURE__ */ d.jsx("svg", {
      viewBox: "0 0 16 16",
      "aria-hidden": "true",
      children: /* @__PURE__ */ d.jsx("path", { d: "m5 6.5 3-3 3 3M5 9.5l3 3 3-3" })
    })]
  });
});
T.createContext(null);
T.createContext({
  collapsible: "none",
  icons: !1,
  value: null,
  select: () => {
  }
});
T.createContext(null);
T.createContext(null);
const Om = /* @__PURE__ */ T.forwardRef(function({ value: s, defaultValue: o = 0, onValueChange: c, min: u = -1 / 0, max: g = 1 / 0, step: h = 1, name: v, disabled: m, size: b, className: y, ...p }, w) {
  const S = T.useRef(null);
  T.useImperativeHandle(w, () => S.current), ks(S), Al(S);
  const [E, j] = Er(s, o, c), N = T.useRef({
    value: E,
    defaultValue: o,
    setValue: j
  });
  N.current = {
    value: E,
    defaultValue: o,
    setValue: j
  }, T.useEffect(() => {
    const O = S.current.closest("form");
    if (!O || v == null) return;
    const K = () => {
      const { value: F, defaultValue: ie, setValue: J } = N.current;
      F !== ie && J(ie);
    };
    return O.addEventListener("reset", K), () => O.removeEventListener("reset", K);
  }, [v]);
  const D = (String(h).split(".")[1] ?? "").length, k = (O) => {
    const K = Math.min(g, Math.max(u, Number((E + O * h).toFixed(D))));
    K !== E && j(K);
  }, G = T.useRef(k);
  G.current = k;
  const R = T.useRef(0), H = () => {
    clearTimeout(R.current), clearInterval(R.current);
  };
  T.useEffect(() => H, []);
  const A = (O) => (K) => {
    K.button === 0 && (H(), R.current = window.setTimeout(() => {
      R.current = window.setInterval(() => G.current(O), 100);
    }, 450));
  }, _ = (O, K, F) => {
    const ie = O < 0 ? E <= u : E >= g;
    return /* @__PURE__ */ d.jsx("button", {
      type: "button",
      "aria-label": K,
      "aria-disabled": ie || void 0,
      disabled: m,
      onClick: (J) => J.detail === 0 && k(O),
      onPointerDown: (J) => {
        J.button !== 0 || ie || (k(O), A(O)(J));
      },
      onPointerUp: H,
      onPointerLeave: H,
      onPointerCancel: H,
      children: /* @__PURE__ */ d.jsx("svg", {
        viewBox: "0 0 16 16",
        "aria-hidden": "true",
        children: /* @__PURE__ */ d.jsx("path", { d: F })
      })
    });
  };
  return /* @__PURE__ */ d.jsxs("div", {
    ref: S,
    role: "group",
    className: rt("lg-glass lg-stepper", y),
    "data-disabled": m ? "" : void 0,
    "data-size": b,
    ...p,
    children: [
      _(-1, "Decrease", "M3.5 8h9"),
      _(1, "Increase", "M3.5 8h9M8 3.5v9"),
      /* @__PURE__ */ d.jsx("output", {
        className: "lg-stepper-value",
        "aria-live": "polite",
        children: E
      }),
      v != null && /* @__PURE__ */ d.jsx("input", {
        type: "hidden",
        name: v,
        value: E,
        disabled: m
      })
    ]
  });
}), D2 = 57.9 * (26 / 67), gs = (r) => Math.min(1, Math.max(0, r)), lf = {
  strength: 0.45,
  strengthProperty: "--lg-switch-bend",
  dispersion: 1,
  depth: 2,
  dome: 6,
  splay: 0.4
}, U2 = {
  depth: 0.35,
  bend: 0.6,
  dispersion: 0.5,
  blur: 1,
  zoom: 0.8,
  saturate: 1.45,
  rim: 0.9
}, Dm = 20;
function H2(r, s, o) {
  let c = null, u = null, g = 0;
  const h = () => {
    cancelAnimationFrame(g), u?.destroy(), c?.remove(), u = c = null;
  };
  return Sr((m) => {
    if (si() || o() || rn(r)) return m();
    c = uf(r);
    const b = (S) => c.querySelector(S), y = b(".lg-switch-thumb"), p = b(".lg-thumb-face");
    u = Hs(y, b(".lg-switch-inset"), lf, b(".lg-switch-bed"));
    let w = 0;
    g = requestAnimationFrame(function S() {
      if (w === Dm)
        return h(), m(!0);
      const E = ++w / Dm;
      y.style.transform = `translate(${E * s()}px, -50%) scale(${0.65 + 0.25 * E})`, p.style.opacity = String(1 - 0.85 * E), c.style.setProperty("--lg-lift", String(E)), u.setActive(!0), u.update(), g = requestAnimationFrame(S);
    });
  }, h, () => Ls(r, r.querySelector(".lg-switch-thumb")), r);
}
const ni = /* @__PURE__ */ T.forwardRef(function({ checked: s, defaultChecked: o = !1, onCheckedChange: c, className: u, ...g }, h) {
  const v = T.useRef(null), m = T.useRef(null), b = T.useRef(null), y = T.useRef(null), p = T.useRef(null), w = T.useRef(null), S = T.useRef(null), E = T.useRef(null), [j, N] = Er(s, o, c), D = D2, k = T.useRef({
    checked: j,
    setChecked: N,
    travel: D
  }), G = T.useRef(null), R = T.useRef(null);
  return T.useImperativeHandle(h, () => v.current), T.useEffect(() => {
    k.current = {
      checked: j,
      setChecked: N,
      travel: D
    }, G.current?.position.set(j ? 1 : 0), G.current?.color.set(j ? 1 : 0);
  }, [
    j,
    N,
    D
  ]), T.useEffect(() => {
    G.current?.position.paint();
  }, [D]), T.useEffect(() => {
    const H = v.current, A = [p.current, w.current], _ = S.current, O = E.current, K = () => Hs(_, y.current, lf, m.current), F = Us() && d1(), ie = F ? Qm(_, null, lf, {
      layers: () => [b.current, p.current],
      replaces: m.current,
      tune: U2,
      instead: K
    }) : K();
    let J = 0, ue = 0.65;
    const me = () => {
      _.style.transform = `translate(${J}px, -50%) scale(${ue})`, ie.update();
    }, le = k.current.checked ? 1 : 0, I = It(le, 1e3, 80, (P) => {
      J = P * k.current.travel, me();
    }), Y = It(le, 1e3, 80, (P) => {
      for (const ce of A) ce.style.opacity = String(gs(P));
    }), re = It(0, 2e3, 80, (P) => {
      ue = 0.65 + 0.25 * P, O.style.opacity = String(1 - 0.85 * gs(P)), H.style.setProperty("--lg-lift", String(gs(P))), ie.setActive(P > 0.01), me();
    });
    G.current = {
      position: I,
      color: Y
    }, I.paint(), Y.paint(), re.paint();
    let V = null, ge = !1;
    const Te = () => !!V || H.disabled, xe = F ? Fy((P) => re.set(P, !0), Te) : R.current = H2(H, () => k.current.travel, Te), He = () => {
      I.set(k.current.checked ? 1 : 0), Y.set(k.current.checked ? 1 : 0);
    }, M = (P) => {
      const ce = V;
      if (V = null, re.set(0), ce && H.hasPointerCapture(ce.id) && H.releasePointerCapture(ce.id), P === void 0 || P === k.current.checked) return He();
      k.current.setChecked(P), requestAnimationFrame(He);
    }, W = (P) => {
      if (!P.isPrimary || P.button !== 0 || H.disabled) return;
      P.preventDefault(), ge = !1;
      const ce = H.getBoundingClientRect();
      V = {
        id: P.pointerId,
        x: P.clientX,
        y: P.clientY,
        from: k.current.checked ? 1 : 0,
        moved: !1,
        at: performance.now(),
        box: ce,
        scale: H.offsetWidth && ce.width ? ce.width / H.offsetWidth : 1
      }, H.setPointerCapture(P.pointerId), re.set(1);
    }, ne = (P) => {
      if (P.pointerId !== V?.id) return;
      const ce = (P.clientX - V.x) / V.scale, Se = Math.abs(P.clientY - V.y);
      if (!tf(V.at, V.moved) && Se > 10 && Se > Math.abs(ce) + 4)
        return ge = !0, M();
      if (!V.moved && Math.abs(ce) < 4) return;
      V.moved = !0;
      const C = V.from + ce / k.current.travel, ee = C < 0 ? C : C > 1 ? C - 1 : 0;
      I.set(gs(C) + ee / 22), Y.set(C > 0.5 ? 1 : 0);
    }, oe = (P) => {
      if (P.pointerId !== V?.id) return;
      ge = !0;
      const { from: ce, x: Se, moved: C, box: ee, scale: de } = V, Ne = ce + (P.clientX - Se) / de / k.current.travel, Me = P.clientY >= ee.top - 24 && P.clientY <= ee.bottom + 24;
      M(C ? Ne > 0.5 : Me ? !k.current.checked : void 0);
    }, he = (P) => {
      V && P.cancelable && tf(V.at, V.moved) && P.preventDefault();
    }, Z = () => {
      V && (ge = !0, M());
    }, se = () => {
      ge ? ge = !1 : H.disabled || k.current.setChecked(!k.current.checked);
    };
    return H.addEventListener("pointerdown", W), H.addEventListener("pointermove", ne), H.addEventListener("pointerup", oe), H.addEventListener("pointercancel", Z), H.addEventListener("lostpointercapture", Z), H.addEventListener("touchmove", he, { passive: !1 }), H.addEventListener("click", se), () => {
      G.current = null, R.current = null, xe(), [
        I,
        Y,
        re
      ].forEach((P) => P.stop()), ie.destroy(), H.removeEventListener("pointerdown", W), H.removeEventListener("pointermove", ne), H.removeEventListener("pointerup", oe), H.removeEventListener("pointercancel", Z), H.removeEventListener("lostpointercapture", Z), H.removeEventListener("touchmove", he), H.removeEventListener("click", se);
    };
  }, []), T.useEffect(() => {
    g.disabled || R.current?.retry();
  }, [g.disabled]), /* @__PURE__ */ d.jsxs("button", {
    ref: v,
    type: "button",
    role: "switch",
    "aria-checked": j,
    className: rt("lg-switch", u),
    ...g,
    children: [
      /* @__PURE__ */ d.jsx("span", {
        ref: m,
        className: "lg-switch-bed",
        "aria-hidden": !0,
        children: /* @__PURE__ */ d.jsx("span", {
          ref: b,
          className: "lg-switch-track",
          children: /* @__PURE__ */ d.jsx("span", {
            ref: p,
            className: "lg-switch-fill"
          })
        })
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: y,
        className: "lg-switch-bed lg-switch-inset",
        "aria-hidden": !0,
        children: /* @__PURE__ */ d.jsx("span", {
          className: "lg-switch-track",
          children: /* @__PURE__ */ d.jsx("span", {
            ref: w,
            className: "lg-switch-fill"
          })
        })
      }),
      /* @__PURE__ */ d.jsx("span", {
        ref: S,
        className: "lg-switch-thumb",
        "aria-hidden": !0,
        children: /* @__PURE__ */ d.jsx("span", {
          ref: E,
          className: "lg-thumb-face"
        })
      })
    ]
  });
}), L2 = /* @__PURE__ */ T.forwardRef(function({ title: s, subtitle: o, className: c, ...u }, g) {
  return /* @__PURE__ */ d.jsxs("div", {
    ref: g,
    className: rt("lg-toolbar-title", c),
    ...u,
    children: [/* @__PURE__ */ d.jsx("span", {
      className: "lg-toolbar-title-text",
      children: s
    }), o != null && o !== !1 && /* @__PURE__ */ d.jsx("span", {
      className: "lg-toolbar-subtitle",
      children: o
    })]
  });
}), k2 = (r) => Array.isArray(r) && r.every((s) => s != null && typeof s == "object" && !T.isValidElement(s) && "label" in s);
function B2({ items: r }) {
  const s = T.useRef(null);
  return ks(s), Al(s), /* @__PURE__ */ d.jsx("div", {
    ref: s,
    role: "group",
    className: "lg-glass lg-toolbar-group",
    children: r.map((o, c) => {
      const u = {
        className: "lg-toolbar-item",
        "aria-label": o.icon == null ? void 0 : o.label,
        title: o.icon == null ? void 0 : o.label,
        onClick: o.onSelect,
        children: o.icon ?? o.label
      };
      return o.href != null && !o.disabled ? /* @__PURE__ */ d.jsx("a", {
        href: o.href,
        target: o.target,
        rel: o.target === "_blank" ? "noopener" : void 0,
        draggable: !1,
        ...u
      }, c) : /* @__PURE__ */ d.jsx("button", {
        type: "button",
        "aria-pressed": o.pressed,
        disabled: o.disabled,
        ...u
      }, c);
    })
  });
}
const q2 = /* @__PURE__ */ T.forwardRef(function({ items: s, className: o, onKeyDown: c, ...u }, g) {
  const h = T.useRef(null);
  T.useImperativeHandle(g, () => h.current);
  const v = (m) => {
    if (c?.(m), m.defaultPrevented || !m.target.matches(".lg-toolbar-item")) return;
    const b = getComputedStyle(h.current).direction === "rtl" ? "ArrowLeft" : "ArrowRight", y = b === "ArrowLeft" ? "ArrowRight" : "ArrowLeft", p = m.key === b ? 1 : m.key === y ? -1 : 0, w = m.key === "Home" ? 0 : m.key === "End" ? -1 : null;
    if (!p && w === null) return;
    const S = [...h.current.querySelectorAll(".lg-toolbar-item:not(:disabled)")], E = w === null ? S[S.indexOf(m.target) + p] : S.at(w);
    E && (m.preventDefault(), E.focus());
  };
  return /* @__PURE__ */ d.jsx("div", {
    ref: h,
    role: "toolbar",
    className: rt("lg-toolbar", o),
    onKeyDown: v,
    ...u,
    children: s.map((m, b) => m === "spacer" ? /* @__PURE__ */ d.jsx("span", { className: "lg-toolbar-spacer" }, b) : k2(m) ? /* @__PURE__ */ d.jsx(B2, { items: m }, b) : /* @__PURE__ */ d.jsx("div", {
      className: "lg-toolbar-slot",
      children: m
    }, b))
  });
});
Ey(Ty);
function G2() {
  const r = T.useRef(null);
  return T.useEffect(() => {
    const s = r.current;
    if (!s) return;
    const o = s.getContext("2d");
    if (!o) return;
    const c = window.matchMedia("(prefers-reduced-motion: reduce)").matches, u = (m) => {
      const b = s.clientWidth || window.innerWidth, y = s.clientHeight || window.innerHeight, p = Math.min(window.devicePixelRatio || 1, 2);
      (s.width !== Math.floor(b * p) || s.height !== Math.floor(y * p)) && (s.width = Math.floor(b * p), s.height = Math.floor(y * p)), o.setTransform(p, 0, 0, p, 0, 0);
      const w = o.createLinearGradient(0, 0, b, y);
      w.addColorStop(0, "#050810"), w.addColorStop(0.55, "#070d18"), w.addColorStop(1, "#04060c"), o.fillStyle = w, o.fillRect(0, 0, b, y);
      const S = (D, k, G, R, H) => {
        const A = o.createRadialGradient(D, k, 0, D, k, G);
        A.addColorStop(0, R.replace("ALPHA", String(H))), A.addColorStop(1, R.replace("ALPHA", "0")), o.fillStyle = A, o.fillRect(D - G, k - G, G * 2, G * 2);
      }, E = c ? 0 : m / 1e3, j = Math.max(b, y);
      S(
        b * 0.18 + Math.sin(E * 0.11) * b * 0.06,
        y * 0.22 + Math.cos(E * 0.09) * y * 0.05,
        j * 0.55,
        "rgba(34, 214, 184, ALPHA)",
        0.3
      ), S(
        b * 0.82 + Math.cos(E * 0.08) * b * 0.07,
        y * 0.3 + Math.sin(E * 0.12) * y * 0.06,
        j * 0.52,
        "rgba(88, 118, 255, ALPHA)",
        0.3
      ), S(
        b * 0.55 + Math.sin(E * 0.07 + 1.7) * b * 0.09,
        y * 0.85 + Math.cos(E * 0.1) * y * 0.04,
        j * 0.6,
        "rgba(186, 79, 255, ALPHA)",
        0.2
      ), S(
        b * 0.45,
        y * 0.55,
        j * 0.42,
        "rgba(20, 230, 170, ALPHA)",
        0.08
      );
      const N = o.createRadialGradient(
        b / 2,
        y / 2,
        Math.min(b, y) * 0.25,
        b / 2,
        y / 2,
        Math.max(b, y) * 0.75
      );
      N.addColorStop(0, "rgba(0,0,0,0)"), N.addColorStop(1, "rgba(0,0,0,0.55)"), o.fillStyle = N, o.fillRect(0, 0, b, y);
    };
    let g = 0, h = 0;
    const v = (m) => {
      c && g > 0 || (u(m), g += 1, c || (h = window.requestAnimationFrame(v)));
    };
    return h = window.requestAnimationFrame(v), () => {
      h && window.cancelAnimationFrame(h);
    };
  }, []), /* @__PURE__ */ d.jsx("canvas", { ref: r, className: "lg-aurora", "data-glisse-backdrop": "", "aria-hidden": "true" });
}
const Y2 = "popopx.adminToken", X2 = "popopx.apiBase", $2 = "studio_csrf", fv = "X-CSRF-Token", V2 = /* @__PURE__ */ new Set(["POST", "PUT", "PATCH", "DELETE"]);
class Tr extends Error {
  constructor(o, c) {
    super(c);
    k0(this, "status");
    this.status = o;
  }
}
function Q2() {
  try {
    localStorage.removeItem(Y2), localStorage.removeItem(X2);
  } catch {
  }
}
function Z2() {
  return window.location.origin.replace(/\/+$/, "");
}
function _r(r) {
  if (!r.startsWith("/") || r.startsWith("//"))
    throw new Tr(0, "管理 API 只允许同源路径");
  return Z2() + r;
}
function gv() {
  const r = document.cookie.match(new RegExp(`(?:^|;\\s*)${$2}=([^;]*)`));
  return r ? decodeURIComponent(r[1]) : "";
}
async function Ge(r, s = {}) {
  const o = (s.method || "GET").toUpperCase(), c = { "Content-Type": "application/json" };
  if (V2.has(o)) {
    const h = gv();
    h && (c[fv] = h);
  }
  const u = await fetch(_r(r), {
    method: o,
    headers: c,
    credentials: "same-origin",
    redirect: "error",
    body: s.body === void 0 ? void 0 : JSON.stringify(s.body)
  });
  let g = null;
  try {
    g = await u.json();
  } catch {
    g = null;
  }
  if (!u.ok) {
    u.status === 401 && window.dispatchEvent(new CustomEvent("lg-console-unauthorized"));
    const h = g && (g.description || g.detail && g.detail.description || g.detail);
    throw new Tr(
      u.status,
      String(h || u.statusText || "request failed")
    );
  }
  return g;
}
async function K2(r) {
  const s = await fetch(_r("/api/admin/session/cookie"), {
    method: "POST",
    headers: { "X-Studio-Token": r },
    credentials: "same-origin",
    redirect: "error"
  });
  if (!s.ok)
    throw new Tr(s.status, "管理员令牌校验失败");
}
async function J2() {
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
async function F2() {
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
  const s = await fetch(
    _r("/api/admin/audit-logs/export?format=" + r),
    { credentials: "same-origin", redirect: "error" }
  );
  if (!s.ok)
    throw s.status === 401 && window.dispatchEvent(new CustomEvent("lg-console-unauthorized")), new Tr(s.status, s.statusText || "export failed");
  const o = await s.blob(), c = URL.createObjectURL(o), u = document.createElement("a");
  u.href = c, u.download = "admin-audit." + r, document.body.appendChild(u), u.click(), u.remove(), URL.revokeObjectURL(c);
}
function lt(r) {
  const { title: s, subtitle: o, actions: c, children: u, className: g } = r;
  return /* @__PURE__ */ d.jsxs(hf, { className: "lg-card" + (g ? " " + g : ""), style: { borderRadius: 22 }, children: [
    (s !== void 0 || c !== void 0) && /* @__PURE__ */ d.jsxs("div", { className: "lg-card-head", children: [
      /* @__PURE__ */ d.jsxs("div", { children: [
        s !== void 0 && /* @__PURE__ */ d.jsx("h2", { children: s }),
        o !== void 0 && /* @__PURE__ */ d.jsx("div", { className: "lg-sub", children: o })
      ] }),
      c !== void 0 && /* @__PURE__ */ d.jsx("div", { className: "lg-card-actions", children: c })
    ] }),
    u
  ] });
}
function be(r) {
  return /* @__PURE__ */ d.jsx("span", { className: "lg-chip" + (r.tone ? " " + r.tone : ""), title: r.title, children: r.children });
}
function W2(r) {
  return /* @__PURE__ */ d.jsx("span", { className: "lg-dot" + (r.tone ? " " + r.tone : ""), "aria-hidden": "true" });
}
function ii(r) {
  return /* @__PURE__ */ d.jsx("dl", { className: "lg-kv", children: r.items.map((s, o) => /* @__PURE__ */ d.jsxs("div", { children: [
    /* @__PURE__ */ d.jsx("dt", { children: s.label }),
    /* @__PURE__ */ d.jsx("dd", { dir: "auto", children: s.value })
  ] }, o)) });
}
function Wt(r) {
  return /* @__PURE__ */ d.jsx("div", { className: "lg-empty", children: r.children });
}
function Bs(r) {
  const s = String(r || "").toLowerCase();
  if (s === "running" || s === "succeeded" || s === "success" || s === "workspace_cleanup") return "ok";
  if (s === "starting" || s === "provisioning" || s === "queued" || s === "created" || s === "awaiting_user" || s === "waiting" || s === "pending") return "warn";
  if (s === "error" || s === "failed" || s === "refused" || s === "cancelled" || s === "timeout" || s === "denied") return "bad";
}
function As(r) {
  const s = Number(r || 0);
  if (!s) return "—";
  try {
    return new Date(s * 1e3).toLocaleString();
  } catch {
    return "—";
  }
}
function I2(r) {
  const s = Math.max(0, Math.floor(Number(r || 0)));
  if (!s) return "—";
  const o = Math.floor(s / 86400), c = Math.floor(s % 86400 / 3600), u = Math.floor(s % 3600 / 60);
  return o ? o + "d " + c + "h" : c ? c + "h " + u + "m" : u + "m " + s % 60 + "s";
}
function Nl(r) {
  return Number(r || 0).toLocaleString();
}
function hs(r, s = 10) {
  const o = String(r || "");
  return o.length <= s ? o || "—" : o.slice(0, s) + "…";
}
function Be(r) {
  return r instanceof Error ? r.message : String(r);
}
function Cs(r) {
  return r.map((s) => ({
    value: String(s.id),
    label: String(s.display_name || s.name || s.id)
  }));
}
function P2(r) {
  const { bots: s, t: o, notify: c } = r, [u, g] = T.useState(null), [h, v] = T.useState([]), [m, b] = T.useState(!0), [y, p] = T.useState(""), [w, S] = T.useState(""), [E, j] = T.useState(""), [N, D] = T.useState("{}"), [k, G] = T.useState(!1), [R, H] = T.useState(""), [A, _] = T.useState(!1), [O, K] = T.useState(null), [F, ie] = T.useState(null), [J, ue] = T.useState(!1), [me, le] = T.useState(!1), [I, Y] = T.useState(""), [re, V] = T.useState(null), [ge, Te] = T.useState(""), xe = T.useCallback(async () => {
    const [C, ee] = await Promise.all([
      Ge("/api/agent/orch"),
      Ge("/api/admin/audit-logs?limit=40")
    ]);
    g(C), v(Array.isArray(ee.logs) ? ee.logs : []);
  }, []);
  T.useEffect(() => {
    xe().catch((C) => c(Be(C), "bad"));
  }, [xe, c]), T.useEffect(() => {
    if (!m) return;
    const C = window.setInterval(() => {
      xe().catch(() => {
      });
    }, 5e3);
    return () => window.clearInterval(C);
  }, [m, xe]);
  const He = T.useMemo(() => (Array.isArray(u?.capabilities) ? u.capabilities : []).filter((ee) => ee.available), [u]);
  T.useEffect(() => {
    s.length && (p((C) => s.some((ee) => ee.id === C) ? C : String(s[0].id)), S((C) => {
      if (s.some((de) => de.id === C) && C !== String(s[0].id)) return C;
      const ee = s.find((de) => de.id !== String(s[0].id));
      return ee ? String(ee.id) : "";
    }));
  }, [s]), T.useEffect(() => {
    !E && He.length && j(String(He[0].capability));
  }, [E, He]);
  const M = Array.isArray(u?.grants) ? u.grants : [], W = Array.isArray(u?.tasks) ? u.tasks : [], ne = u?.ledger || {}, oe = async () => {
    G(!0), H("");
    try {
      let C = {};
      N.trim() && (C = JSON.parse(N));
      const de = (await Ge("/api/agent/orch/dispatch", {
        method: "POST",
        body: {
          origin_bot_id: y,
          target_bot_id: w,
          capability: E,
          args: C
        }
      })).task || {};
      H(`${de.id || "?"} · ${de.status || "?"}${de.correlation_id ? " · " + de.correlation_id : ""}`), c(o("msg_saved"), de.status === "refused" ? "bad" : "ok"), xe().catch(() => {
      });
    } catch (C) {
      H(Be(C)), c(Be(C), "bad");
    } finally {
      G(!1);
    }
  }, he = async (C, ee, de) => {
    try {
      ee === "enabled" ? await Ge(`/api/agent/orch/grants/${C.id}/toggle?enabled=${de}`, { method: "POST", body: {} }) : await Ge("/api/agent/orch/grants", {
        method: "POST",
        body: {
          origin_bot_id: C.origin_bot_id,
          target_bot_id: C.target_bot_id,
          capability: C.capability,
          max_hops: C.max_hops,
          max_concurrent: C.max_concurrent,
          timeout_seconds: C.timeout_seconds,
          enabled: !!C.enabled,
          require_approval: de
        }
      }), xe().catch(() => {
      });
    } catch (Ne) {
      c(Be(Ne), "bad");
    }
  }, Z = async () => {
    if (O)
      try {
        await Ge(`/api/agent/orch/grants/${O.id}/delete`, { method: "POST", body: {} }), K(null), c(o("msg_saved"), "ok"), xe().catch(() => {
        });
      } catch (C) {
        c(Be(C), "bad");
      }
  }, se = async (C, ee) => {
    Te(C.id);
    try {
      await Ge(`/api/v1/tasks/${encodeURIComponent(C.id)}/approve`, {
        method: "POST",
        body: { approved: ee }
      }), c(`${o(ee ? "orch_approve" : "a2a_decline")} · ${hs(C.id)}`, "ok"), xe().catch(() => {
      });
    } catch (de) {
      c(Be(de), "bad");
    } finally {
      Te("");
    }
  }, P = async (C) => {
    Te(C.id);
    try {
      await Ge(`/api/v1/tasks/${encodeURIComponent(C.id)}/cancel`, { method: "POST", body: {} }), c(`${o("orch_cancel")} · ${hs(C.id)}`, "ok"), xe().catch(() => {
      });
    } catch (ee) {
      c(Be(ee), "bad");
    } finally {
      Te("");
    }
  }, ce = async (C) => {
    ue(!0), ie(null);
    try {
      ie(await Ge(`/api/v1/tasks/${encodeURIComponent(C.id)}`));
    } catch (ee) {
      ie({ error: Be(ee) });
    }
  }, Se = async () => {
    const C = I.trim();
    if (C)
      try {
        V(await Ge(`/api/agent/orch/replay?correlation_id=${encodeURIComponent(C)}`));
      } catch (ee) {
        V({ error: Be(ee) });
      }
  };
  return /* @__PURE__ */ d.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ d.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ d.jsxs("div", { children: [
        /* @__PURE__ */ d.jsx("h1", { children: o("nav_orch") }),
        /* @__PURE__ */ d.jsx("p", { className: "lg-view-sub", children: o("orch_policy") })
      ] }),
      /* @__PURE__ */ d.jsxs("div", { className: "lg-head-actions", children: [
        /* @__PURE__ */ d.jsxs("span", { className: "lg-live", children: [
          /* @__PURE__ */ d.jsx(ni, { "aria-label": "Live refresh", checked: m, onCheckedChange: b }),
          " Live"
        ] }),
        /* @__PURE__ */ d.jsx(we, { onClick: () => xe().catch((C) => c(Be(C), "bad")), children: o("action_refresh") })
      ] })
    ] }),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
      /* @__PURE__ */ d.jsxs(be, { tone: "info", children: [
        "inflight ",
        Array.isArray(u?.inflight) ? u.inflight.length : 0
      ] }),
      /* @__PURE__ */ d.jsxs(be, { children: [
        "tasks ",
        Number(ne.total || 0)
      ] }),
      /* @__PURE__ */ d.jsxs(be, { tone: "ok", children: [
        "done ",
        Number(ne.by_status?.workspace_cleanup || 0) + Number(ne.by_status?.succeeded || 0)
      ] }),
      /* @__PURE__ */ d.jsxs(be, { tone: "warn", children: [
        "awaiting ",
        Number(ne.by_status?.awaiting_user || 0)
      ] }),
      /* @__PURE__ */ d.jsxs(be, { tone: "bad", children: [
        "refused ",
        Number(ne.by_status?.refused || 0)
      ] }),
      /* @__PURE__ */ d.jsxs(be, { children: [
        "active grants ",
        Number(ne.active_grants || 0)
      ] }),
      M.some((C) => C.require_approval) && /* @__PURE__ */ d.jsx(be, { tone: "warn", children: "manual approval on" })
    ] }),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-grid orch", children: [
      /* @__PURE__ */ d.jsxs("div", { className: "lg-col", children: [
        /* @__PURE__ */ d.jsxs(
          lt,
          {
            title: o("orch_grants"),
            subtitle: M.length ? o("orch_policy") : o("orch_no_grants"),
            actions: /* @__PURE__ */ d.jsx(we, { size: "sm", variant: "filled", onClick: () => _(!0), children: o("orch_grant_add") }),
            children: [
              M.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: o("orch_no_grants") }),
              /* @__PURE__ */ d.jsx("div", { className: "lg-list", children: M.map((C) => /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
                /* @__PURE__ */ d.jsxs("div", { className: "lg-row-main", children: [
                  /* @__PURE__ */ d.jsxs("div", { className: "lg-row-title", children: [
                    /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: C.origin_bot_id }),
                    /* @__PURE__ */ d.jsx("span", { className: "lg-arrow", children: "→" }),
                    /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: C.target_bot_id })
                  ] }),
                  /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
                    /* @__PURE__ */ d.jsx(be, { tone: "info", children: C.capability }),
                    /* @__PURE__ */ d.jsx(be, { children: `hops ${C.max_hops} · conc ${C.max_concurrent} · ${C.timeout_seconds}s` })
                  ] })
                ] }),
                /* @__PURE__ */ d.jsxs("div", { className: "lg-row-controls", children: [
                  /* @__PURE__ */ d.jsxs("label", { className: "lg-toggle", children: [
                    /* @__PURE__ */ d.jsx(
                      ni,
                      {
                        "aria-label": `Grant ${C.id} enabled`,
                        checked: !!C.enabled,
                        onCheckedChange: (ee) => he(C, "enabled", ee)
                      }
                    ),
                    /* @__PURE__ */ d.jsx("span", { children: C.enabled ? o("action_enable") : o("action_disable") })
                  ] }),
                  /* @__PURE__ */ d.jsxs("label", { className: "lg-toggle", children: [
                    /* @__PURE__ */ d.jsx(
                      ni,
                      {
                        "aria-label": `Grant ${C.id} requires approval`,
                        checked: !!C.require_approval,
                        onCheckedChange: (ee) => he(C, "require_approval", ee)
                      }
                    ),
                    /* @__PURE__ */ d.jsx("span", { children: o("workflow_awaiting") })
                  ] }),
                  /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => K(C), children: o("orch_revoke") })
                ] })
              ] }, C.id)) })
            ]
          }
        ),
        /* @__PURE__ */ d.jsxs(lt, { title: o("orch_dispatch"), subtitle: o("orch_origin") + " → " + o("orch_target"), children: [
          /* @__PURE__ */ d.jsxs("div", { className: "lg-form", children: [
            /* @__PURE__ */ d.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: o("orch_origin") }),
              /* @__PURE__ */ d.jsx(Na, { "aria-label": o("orch_origin"), items: Cs(s), value: y, onValueChange: p })
            ] }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: o("orch_target") }),
              /* @__PURE__ */ d.jsx(Na, { "aria-label": o("orch_target"), items: Cs(s), value: w, onValueChange: S })
            ] })
          ] }),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-form", children: [
            /* @__PURE__ */ d.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: o("orch_capability") }),
              /* @__PURE__ */ d.jsx(
                Na,
                {
                  "aria-label": o("orch_capability"),
                  items: He.map((C) => ({ value: String(C.capability), label: String(C.capability) })),
                  value: E,
                  onValueChange: j
                }
              )
            ] }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-grow", children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "args JSON" }),
              /* @__PURE__ */ d.jsx(
                Ht,
                {
                  "aria-label": "args JSON",
                  value: N,
                  onValueChange: D,
                  placeholder: '{"prompt": "hi"}'
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-card-foot", children: [
            /* @__PURE__ */ d.jsx(
              we,
              {
                variant: "filled",
                loading: k,
                disabled: !y || !w || y === w || !E,
                onClick: oe,
                children: o("orch_dispatch")
              }
            ),
            y && w && y === w && /* @__PURE__ */ d.jsx("span", { className: "lg-note", children: o("orch_same_bot") }),
            R && /* @__PURE__ */ d.jsx("span", { className: "lg-mono lg-note", dir: "auto", children: R })
          ] })
        ] }),
        /* @__PURE__ */ d.jsxs(
          lt,
          {
            title: o("a2a_audit"),
            subtitle: "admin_audit_logs · newest first",
            actions: /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => xe().catch(() => {
            }), children: o("action_refresh") }),
            children: [
              /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
                /* @__PURE__ */ d.jsx(
                  Ht,
                  {
                    "aria-label": "Correlation id",
                    value: I,
                    onValueChange: Y,
                    placeholder: "correlation_id"
                  }
                ),
                /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => {
                  le(!0), Se();
                }, children: o("orch_replay") })
              ] }),
              /* @__PURE__ */ d.jsxs("div", { className: "lg-scrollbox", children: [
                h.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: o("a2a_empty") }),
                h.map((C) => /* @__PURE__ */ d.jsxs("div", { className: "lg-feed-row", children: [
                  /* @__PURE__ */ d.jsx("span", { className: "lg-mono lg-feed-time", dir: "auto", children: As(C.created_at || C.ts) }),
                  /* @__PURE__ */ d.jsx("span", { className: "lg-feed-action", children: C.action }),
                  /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: C.bot_id || C.target || "—" }),
                  /* @__PURE__ */ d.jsx("span", { className: "lg-note", children: (C.fields || []).join(", ") })
                ] }, C.id))
              ] })
            ]
          }
        )
      ] }),
      /* @__PURE__ */ d.jsxs("div", { className: "lg-col", children: [
        /* @__PURE__ */ d.jsxs(
          lt,
          {
            title: o("orch_tasks"),
            subtitle: "sqlite ledger · one row per dispatch",
            actions: /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => xe().catch(() => {
            }), children: o("action_refresh") }),
            children: [
              W.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: o("orch_empty") }),
              /* @__PURE__ */ d.jsx("div", { className: "lg-scrollbox tall", children: W.map((C) => {
                const ee = C.status === "awaiting_user", de = ["running", "created", "queued", "pending"].includes(String(C.status));
                return /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
                  /* @__PURE__ */ d.jsxs("div", { className: "lg-row-main", children: [
                    /* @__PURE__ */ d.jsxs("div", { className: "lg-row-title", children: [
                      /* @__PURE__ */ d.jsx("button", { type: "button", className: "lg-link mono", onClick: () => ce(C), children: hs(C.id, 12) }),
                      /* @__PURE__ */ d.jsx(be, { tone: Bs(String(C.status)), children: C.status }),
                      /* @__PURE__ */ d.jsx(be, { tone: "info", children: C.capability })
                    ] }),
                    /* @__PURE__ */ d.jsxs("div", { className: "lg-note lg-mono", dir: "auto", children: [
                      C.origin_bot_id,
                      " → ",
                      C.target_bot_id,
                      " · ",
                      As(C.created_at),
                      C.correlation_id ? ` · ${hs(C.correlation_id, 14)}` : ""
                    ] }),
                    C.error && /* @__PURE__ */ d.jsx("div", { className: "lg-error", children: String(C.error) })
                  ] }),
                  /* @__PURE__ */ d.jsxs("div", { className: "lg-row-controls", children: [
                    ee && /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
                      /* @__PURE__ */ d.jsx(
                        we,
                        {
                          size: "sm",
                          variant: "filled",
                          loading: ge === C.id,
                          onClick: () => se(C, !0),
                          children: o("orch_approve")
                        }
                      ),
                      /* @__PURE__ */ d.jsx(we, { size: "sm", loading: ge === C.id, onClick: () => se(C, !1), children: o("a2a_decline") })
                    ] }),
                    de && /* @__PURE__ */ d.jsx(we, { size: "sm", loading: ge === C.id, onClick: () => P(C), children: o("orch_cancel") })
                  ] })
                ] }, C.id);
              }) })
            ]
          }
        ),
        /* @__PURE__ */ d.jsxs(lt, { title: o("orch_caps"), subtitle: o("orch_policy"), children: [
          /* @__PURE__ */ d.jsx("div", { className: "lg-chips", children: He.map((C) => /* @__PURE__ */ d.jsx(be, { tone: C.writes ? "warn" : void 0, title: C.summary, children: C.capability }, C.capability)) }),
          u?.limits && /* @__PURE__ */ d.jsx(
            ii,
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
    /* @__PURE__ */ d.jsx(
      ew,
      {
        open: A,
        bots: s,
        capabilities: He,
        t: o,
        onClose: () => _(!1),
        onSaved: () => {
          _(!1), c(o("msg_saved"), "ok"), xe().catch(() => {
          });
        },
        notify: c
      }
    ),
    /* @__PURE__ */ d.jsx(
      Ss,
      {
        open: O !== null,
        onOpenChange: (C) => {
          C || K(null);
        },
        title: o("orch_revoke") + " ?",
        description: O ? `${O.origin_bot_id} → ${O.target_bot_id} · ${O.capability}` : "",
        actions: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => K(null), children: o("action_cancel") }),
          /* @__PURE__ */ d.jsx(we, { destructive: !0, onClick: Z, children: o("orch_revoke") })
        ] })
      }
    ),
    /* @__PURE__ */ d.jsx(
      oi,
      {
        open: J,
        onOpenChange: ue,
        title: "Task detail",
        footer: /* @__PURE__ */ d.jsx(we, { onClick: () => ue(!1), children: o("action_cancel") }),
        children: F ? /* @__PURE__ */ d.jsx("pre", { className: "lg-json", dir: "ltr", children: JSON.stringify(F, null, 2) }) : /* @__PURE__ */ d.jsx(ef, { "aria-label": "Loading task" })
      }
    ),
    /* @__PURE__ */ d.jsx(
      oi,
      {
        open: me,
        onOpenChange: le,
        title: o("orch_replay"),
        footer: /* @__PURE__ */ d.jsx(we, { onClick: () => le(!1), children: o("action_cancel") }),
        children: re ? /* @__PURE__ */ d.jsx("pre", { className: "lg-json", dir: "ltr", children: JSON.stringify(re, null, 2) }) : /* @__PURE__ */ d.jsx(ef, { "aria-label": "Loading replay" })
      }
    )
  ] });
}
function ew(r) {
  const { open: s, bots: o, capabilities: c, t: u, onClose: g, onSaved: h, notify: v } = r, [m, b] = T.useState(""), [y, p] = T.useState(""), [w, S] = T.useState(""), [E, j] = T.useState(1), [N, D] = T.useState(4), [k, G] = T.useState("20"), [R, H] = T.useState(!1), [A, _] = T.useState(!1);
  T.useEffect(() => {
    !s || !o.length || (b((K) => o.some((F) => F.id === K) ? K : String(o[0].id)), p((K) => {
      if (o.some((ie) => ie.id === K) && K !== String(o[0]?.id)) return K;
      const F = o.find((ie) => ie.id !== String(o[0]?.id));
      return F ? String(F.id) : "";
    }));
  }, [s, o]), T.useEffect(() => {
    c.length && !c.some((K) => K.capability === w) && S(String(c[0].capability));
  }, [c, w]);
  const O = async () => {
    _(!0);
    try {
      await Ge("/api/agent/orch/grants", {
        method: "POST",
        body: {
          origin_bot_id: m,
          target_bot_id: y,
          capability: w,
          max_hops: E,
          max_concurrent: N,
          timeout_seconds: Number(k) || 20,
          enabled: !0,
          require_approval: R
        }
      }), h();
    } catch (K) {
      v(Be(K), "bad");
    } finally {
      _(!1);
    }
  };
  return /* @__PURE__ */ d.jsx(
    oi,
    {
      open: s,
      onOpenChange: (K) => {
        K || g();
      },
      title: u("orch_grant_add"),
      footer: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
        /* @__PURE__ */ d.jsx(we, { onClick: g, children: u("action_cancel") }),
        /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: A, disabled: !m || !y || m === y || !w, onClick: O, children: u("action_save") })
      ] }),
      children: /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_origin") }),
        /* @__PURE__ */ d.jsx(Na, { "aria-label": u("orch_origin"), items: Cs(o), value: m, onValueChange: b }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_target") }),
        /* @__PURE__ */ d.jsx(Na, { "aria-label": u("orch_target"), items: Cs(o), value: y, onValueChange: p }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_capability") }),
        /* @__PURE__ */ d.jsx(
          Na,
          {
            "aria-label": u("orch_capability"),
            items: c.map((K) => ({ value: String(K.capability), label: String(K.capability) })),
            value: w,
            onValueChange: S
          }
        ),
        /* @__PURE__ */ d.jsxs("div", { className: "lg-form", children: [
          /* @__PURE__ */ d.jsxs("div", { children: [
            /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_hops") }),
            /* @__PURE__ */ d.jsx(Om, { "aria-label": u("orch_hops"), value: E, onValueChange: j, min: 1, max: 8 })
          ] }),
          /* @__PURE__ */ d.jsxs("div", { children: [
            /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_concurrent") }),
            /* @__PURE__ */ d.jsx(Om, { "aria-label": u("orch_concurrent"), value: N, onValueChange: D, min: 1, max: 16 })
          ] }),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-grow", children: [
            /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: u("orch_timeout") }),
            /* @__PURE__ */ d.jsx(Ht, { "aria-label": u("orch_timeout"), value: k, onValueChange: G })
          ] })
        ] }),
        /* @__PURE__ */ d.jsxs("label", { className: "lg-toggle", children: [
          /* @__PURE__ */ d.jsx(ni, { "aria-label": u("workflow_awaiting"), checked: R, onCheckedChange: H }),
          /* @__PURE__ */ d.jsx("span", { children: u("workflow_awaiting") })
        ] })
      ] })
    }
  );
}
function tw(r) {
  const { scope: s, t: o } = r;
  if (!s) return /* @__PURE__ */ d.jsx(be, { children: "scope…" });
  if (s.error) return /* @__PURE__ */ d.jsx(be, { tone: "bad", children: `capp_t ${s.error}` });
  if (!s.scoped)
    return /* @__PURE__ */ d.jsx(be, { tone: "info", title: "No capp_t declaration: every privileged capability is refused by default.", children: "Default-deny" });
  const c = Array.isArray(s.grants) ? s.grants : [];
  return /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
    c.length === 0 && /* @__PURE__ */ d.jsx(be, { tone: "info", children: "Default-deny" }),
    c.map((u, g) => {
      const h = String(u.pattern || ""), v = `${u.domain}.${u.action}` + (h && h !== "*" ? ` · ${h}` : "");
      return /* @__PURE__ */ d.jsx(be, { tone: "ok", title: s.capp_t, children: v }, g);
    })
  ] });
}
function lw(r) {
  const { overview: s, botsData: o, scopes: c, t: u, reload: g, notify: h, suppressEmpty: v } = r, [m, b] = T.useState({}), y = o?.bots || [], p = o?.runtime?.bots, w = Array.isArray(p) ? p : [], S = (j) => w.find((N) => N.bot_id === j) || {}, E = async (j, N) => {
    b((D) => ({ ...D, [j]: N }));
    try {
      await Ge(`/api/admin/bots/${encodeURIComponent(j)}/${N}`, { method: "POST", body: {} }), h(`${N} · ${j.slice(0, 10)}`, "ok"), g();
    } catch (D) {
      h(Be(D), "bad");
    } finally {
      b((D) => {
        const k = { ...D };
        return delete k[j], k;
      });
    }
  };
  return /* @__PURE__ */ d.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ d.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ d.jsxs("div", { children: [
        /* @__PURE__ */ d.jsx("h1", { children: u("nav_dashboard") }),
        /* @__PURE__ */ d.jsxs("p", { className: "lg-view-sub", children: [
          "Live state of every ",
          /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: "popopx-cli" }),
          " instance: connection, loopback control port, runtime counters and the capability scope that gates it."
        ] })
      ] }),
      /* @__PURE__ */ d.jsx(we, { onClick: g, children: u("action_refresh") })
    ] }),
    /* @__PURE__ */ d.jsx("div", { className: "lg-grid bots", children: y.map((j) => {
      const N = String(j.id || ""), D = S(N), k = !!(D.running && D.connected), G = String(D.state || j.status || "stopped"), R = c[N];
      return /* @__PURE__ */ d.jsxs(
        lt,
        {
          title: j.display_name || j.name || N,
          subtitle: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: N }),
          actions: /* @__PURE__ */ d.jsx(be, { tone: Bs(G), children: G }),
          children: [
            /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
              /* @__PURE__ */ d.jsxs(be, { title: u("field_port"), children: [
                "port ",
                j.port
              ] }),
              /* @__PURE__ */ d.jsx(be, { tone: k ? "ok" : "warn", children: k ? "connected" : "offline" }),
              /* @__PURE__ */ d.jsx(be, { children: D && D.provisioned ? "provisioned" : "unprovisioned" }),
              D && D.pid ? /* @__PURE__ */ d.jsxs(be, { children: [
                "pid ",
                D.pid
              ] }) : null
            ] }),
            /* @__PURE__ */ d.jsx(
              ii,
              {
                items: [
                  { label: "Uptime", value: I2(D.uptime) },
                  { label: u("dash_events", "Events"), value: Nl(D.events) },
                  { label: "Commands", value: Nl(D.commands) },
                  { label: "Reconnects", value: Nl(D.reconnects) },
                  { label: "Restarts", value: Nl(D.restarts) },
                  { label: "Scoped", value: R ? R.scoped ? "capp_t" : "yes · deny" : "…" }
                ]
              }
            ),
            /* @__PURE__ */ d.jsx("div", { className: "lg-chips", children: /* @__PURE__ */ d.jsx(tw, { scope: R, t: u }) }),
            D.last_error && /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: D.last_error }),
            /* @__PURE__ */ d.jsx("div", { className: "lg-card-foot", children: D.running ? /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
              /* @__PURE__ */ d.jsx(we, { size: "sm", loading: m[N] === "stop", onClick: () => E(N, "stop"), children: u("action_stop") }),
              /* @__PURE__ */ d.jsx(we, { size: "sm", loading: m[N] === "restart", onClick: () => E(N, "restart"), children: u("action_restart") })
            ] }) : /* @__PURE__ */ d.jsx(we, { size: "sm", variant: "filled", loading: m[N] === "start", onClick: () => E(N, "start"), children: u("action_start") }) })
          ]
        },
        N
      );
    }) }),
    y.length === 0 && !v && /* @__PURE__ */ d.jsx(lt, { title: u("nav_bots"), children: /* @__PURE__ */ d.jsx(Wt, { children: u("bots_empty") }) }),
    s && /* @__PURE__ */ d.jsxs("div", { className: "lg-grid two", children: [
      /* @__PURE__ */ d.jsxs(lt, { title: u("dash_messages"), subtitle: "incoming / outgoing across the ledger", children: [
        /* @__PURE__ */ d.jsx(
          ii,
          {
            items: [
              { label: "Incoming", value: Nl(s.messages?.incoming) },
              { label: "Outgoing", value: Nl(s.messages?.outgoing) },
              { label: "Bots", value: Nl(s.bots?.total) },
              { label: "Running", value: Nl(s.running) }
            ]
          }
        ),
        /* @__PURE__ */ d.jsx("div", { className: "lg-chips", children: Object.entries(s.messages?.breakdown || {}).map(([j, N]) => /* @__PURE__ */ d.jsx(be, { children: `${j} · ${Nl(N)}` }, j)) })
      ] }),
      /* @__PURE__ */ d.jsxs(lt, { title: "Runtime", subtitle: `updated ${As(Date.now() / 1e3)}`, children: [
        /* @__PURE__ */ d.jsx(
          ii,
          {
            items: [
              { label: "App", value: s.app || "—" },
              { label: "Version", value: s.version || "—" },
              { label: "Locale", value: s.locale || "—" },
              { label: "CLI", value: s.cli_present ? "present" : "missing" }
            ]
          }
        ),
        (s.warnings || []).map((j, N) => /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: j }, N)),
        (s.gateway_errors || []).slice(-3).map((j, N) => /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: String(j) }, N))
      ] })
    ] })
  ] });
}
const aw = {
  title: "Create your first agent in 30 seconds",
  tagline: "Zero config · built-in templates · no external model",
  step1: "1 · Name & persona",
  step2: "2 · Pick a template",
  step3: "3 · Create the bot",
  nameLabel: "Bot name (display name)",
  namePlaceholder: "e.g. Support Assistant",
  personaLabel: "Persona (optional — the template default is used when empty)",
  personaPlaceholder: "One or two sentences describing how the bot should answer.",
  next: "Next",
  back: "Back",
  create: "Create bot",
  creating: "Creating…",
  loading: "Loading templates…",
  loadFailed: "Could not load the template catalog.",
  retry: "Retry",
  emptyTemplates: "No templates are available.",
  dataDir: "Data dir",
  tokenFile: "Admin token file",
  summary: "Ready to create",
  connectTitle: "Connect this bot",
  connectHint: "Open the connect URI in your client, or scan the QR code. The fingerprint is derived from the local ecosystem key — no extra secrets.",
  fingerprint: "fingerprint",
  copyUri: "Copy connect URI",
  copied: "Copied",
  qrLabel: "Connect QR code",
  playgroundTitle: "Live playground",
  playgroundHint: "Answers are produced fully in-process. Every outgoing delivery pauses for your approval first.",
  messagePlaceholder: "Try a message, e.g. how do refunds work?",
  send: "Send",
  sending: "Sending…",
  approve: "Approve",
  reject: "Reject",
  reasonLabel: "Approval note (optional)",
  approvalNeeded: "Waiting for your approval",
  approved: "Approved · delivered",
  rejected: "Rejected · delivery cancelled",
  intent: "Intent",
  sources: "Knowledge sources",
  done: "Start using the console",
  botCreated: "Bot created",
  template: "Template",
  workflow: "Workflow"
}, nw = {
  title: "30 秒创建首个智能体",
  tagline: "零配置 · 内置模板 · 无需外部模型",
  step1: "1 · 名称与人设",
  step2: "2 · 选择模板",
  step3: "3 · 生成 Bot",
  nameLabel: "Bot 名称（显示名）",
  namePlaceholder: "例如：智能客服",
  personaLabel: "人设（可留空，默认使用模板人设）",
  personaPlaceholder: "一两句话描述这个 Bot 应该怎样回答。",
  next: "下一步",
  back: "上一步",
  create: "生成 Bot",
  creating: "创建中…",
  loading: "正在加载模板…",
  loadFailed: "模板目录加载失败。",
  retry: "重试",
  emptyTemplates: "没有可用模板。",
  dataDir: "数据目录",
  tokenFile: "管理员令牌文件",
  summary: "即将创建",
  connectTitle: "连接这个 Bot",
  connectHint: "在客户端中打开连接串，或直接扫二维码。指纹来自本地生态密钥的域分离派生，不需要额外准备任何密钥。",
  fingerprint: "指纹",
  copyUri: "复制连接串",
  copied: "已复制",
  qrLabel: "连接二维码",
  playgroundTitle: "Live Playground",
  playgroundHint: "回答完全在本进程内生成；每一次外发都要先经过你的审批。",
  messagePlaceholder: "输入一句话试试，例如：怎么退款？",
  send: "发送",
  sending: "发送中…",
  approve: "放行",
  reject: "拒绝",
  reasonLabel: "审批备注（可选）",
  approvalNeeded: "等待人工审批",
  approved: "已放行 · 已交付",
  rejected: "已拒绝 · 交付取消",
  intent: "意图",
  sources: "知识来源",
  done: "开始使用控制台",
  botCreated: "Bot 已创建",
  template: "模板",
  workflow: "工作流"
};
function iw(r) {
  return String(r || "").toLowerCase().startsWith("zh") ? nw : aw;
}
function rw(r) {
  const { qr: s, label: o } = r, c = T.useMemo(() => {
    const u = [];
    return s.rows.forEach((g, h) => {
      g.forEach((v, m) => {
        v && u.push(`M${m} ${h}h1v1h-1z`);
      });
    }), u.join("");
  }, [s]);
  return /* @__PURE__ */ d.jsxs(
    "svg",
    {
      className: "lg-qr",
      role: "img",
      "aria-label": o,
      viewBox: `0 0 ${s.size} ${s.size}`,
      shapeRendering: "crispEdges",
      children: [
        /* @__PURE__ */ d.jsx("rect", { width: s.size, height: s.size, fill: "#fff" }),
        /* @__PURE__ */ d.jsx("path", { d: c, fill: "#000" })
      ]
    }
  );
}
function ow(r) {
  const { connect: s, c: o } = r, [c, u] = T.useState(!1), g = async () => {
    try {
      await navigator.clipboard.writeText(s.uri), u(!0), window.setTimeout(() => u(!1), 2400);
    } catch {
      u(!1);
    }
  };
  return /* @__PURE__ */ d.jsx(lt, { title: o.connectTitle, subtitle: o.connectHint, children: /* @__PURE__ */ d.jsxs("div", { className: "lg-connect", children: [
    /* @__PURE__ */ d.jsx("div", { className: "lg-connect-qr", children: s.qr && /* @__PURE__ */ d.jsx(rw, { qr: s.qr, label: o.qrLabel }) }),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-connect-body", children: [
      /* @__PURE__ */ d.jsx("code", { className: "lg-mono lg-uri", dir: "auto", children: s.uri }),
      /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
        /* @__PURE__ */ d.jsx(be, { title: o.fingerprint, children: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: s.fingerprint }) }),
        /* @__PURE__ */ d.jsx(be, { title: "PAP", children: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: s.pap }) })
      ] }),
      /* @__PURE__ */ d.jsx("div", { className: "lg-card-foot", children: /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: g, children: c ? o.copied : o.copyUri }) })
    ] })
  ] }) });
}
function sw(r) {
  const { botId: s, c: o, notify: c } = r, [u, g] = T.useState([]), [h, v] = T.useState(""), [m, b] = T.useState(!1), [y, p] = T.useState(""), [w, S] = T.useState(""), [E, j] = T.useState(""), N = async () => {
    const k = h.trim();
    if (!(!k || m)) {
      b(!0), j(""), g((G) => [...G, { role: "user", text: k }]), v("");
      try {
        const G = await Ge("/api/admin/quickstart/playground", {
          method: "POST",
          body: { bot_id: s, message: k }
        });
        g((R) => [
          ...R,
          { role: "bot", text: G.answer?.text || "", view: G }
        ]);
      } catch (G) {
        j(Be(G)), g((R) => [...R, { role: "bot", text: `⚠ ${Be(G)}` }]);
      } finally {
        b(!1);
      }
    }
  }, D = async (k, G) => {
    if (!y) {
      p(G), j("");
      try {
        const R = await Ge(
          `/api/admin/quickstart/playground/${encodeURIComponent(k)}/resolve`,
          { method: "POST", body: { decision: G, reason: w.trim() } }
        );
        g((H) => {
          const A = [...H];
          for (let _ = A.length - 1; _ >= 0; _ -= 1)
            if (A[_].view?.run_id === k) {
              A[_] = { ...A[_], view: R };
              break;
            }
          return A;
        }), c(G === "approve" ? o.approved : o.rejected, G === "approve" ? "ok" : "bad");
      } catch (R) {
        j(Be(R)), c(Be(R), "bad");
      } finally {
        p("");
      }
    }
  };
  return /* @__PURE__ */ d.jsxs(lt, { title: o.playgroundTitle, subtitle: o.playgroundHint, children: [
    /* @__PURE__ */ d.jsxs("div", { className: "lg-chat", children: [
      u.map((k, G) => /* @__PURE__ */ d.jsxs("div", { className: "lg-turn " + k.role, children: [
        /* @__PURE__ */ d.jsx("div", { className: "lg-bubble", dir: "auto", children: k.text }),
        k.view && /* @__PURE__ */ d.jsxs("div", { className: "lg-turn-meta", children: [
          /* @__PURE__ */ d.jsx(be, { tone: Bs(k.view.status), children: k.view.status }),
          k.view.answer?.intent && /* @__PURE__ */ d.jsx(be, { children: `${o.intent} · ${k.view.answer.intent}` }),
          (k.view.answer?.sources || []).length > 0 && /* @__PURE__ */ d.jsx(be, { tone: "info", children: `${o.sources} · ${k.view.answer.sources.length}` })
        ] }),
        k.view && (k.view.answer?.sources || []).length > 0 && /* @__PURE__ */ d.jsx("ul", { className: "lg-sources", children: k.view.answer.sources.map((R) => /* @__PURE__ */ d.jsxs("li", { children: [
          /* @__PURE__ */ d.jsx("strong", { dir: "auto", children: R.title }),
          /* @__PURE__ */ d.jsx("p", { dir: "auto", children: R.content })
        ] }, R.id)) }),
        k.view?.approval && /* @__PURE__ */ d.jsxs("div", { className: "lg-approval", children: [
          /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: o.approvalNeeded }),
          /* @__PURE__ */ d.jsx(
            Ht,
            {
              "aria-label": o.reasonLabel,
              value: w,
              onValueChange: S,
              placeholder: o.reasonLabel
            }
          ),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-card-foot", children: [
            /* @__PURE__ */ d.jsx(
              we,
              {
                size: "sm",
                variant: "filled",
                loading: y === "approve",
                onClick: () => D(k.view.run_id, "approve"),
                children: o.approve
              }
            ),
            /* @__PURE__ */ d.jsx(
              we,
              {
                size: "sm",
                loading: y === "reject",
                onClick: () => D(k.view.run_id, "reject"),
                children: o.reject
              }
            )
          ] })
        ] })
      ] }, G)),
      u.length === 0 && /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: o.playgroundHint })
    ] }),
    E && /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: E }),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-chat-input", children: [
      /* @__PURE__ */ d.jsx(
        Ht,
        {
          "aria-label": o.messagePlaceholder,
          value: h,
          onValueChange: v,
          placeholder: o.messagePlaceholder
        }
      ),
      /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: m, onClick: N, children: m ? o.sending : o.send })
    ] })
  ] });
}
function cw(r) {
  const { locale: s, created: o, onCreated: c, onDismiss: u, notify: g } = r, h = T.useMemo(() => iw(s), [s]), [v, m] = T.useState(null), [b, y] = T.useState(""), [p, w] = T.useState(1), [S, E] = T.useState(""), [j, N] = T.useState(""), [D, k] = T.useState(""), [G, R] = T.useState(!1), [H, A] = T.useState(""), _ = T.useCallback(async () => {
    y("");
    try {
      const J = await Ge("/api/admin/quickstart");
      m(J), k((ue) => ue || String(J.templates[0]?.id || ""));
    } catch (J) {
      y(Be(J));
    }
  }, []);
  T.useEffect(() => {
    o || _();
  }, [o, _]);
  const O = T.useMemo(
    () => Array.isArray(v?.templates) ? v.templates : [],
    [v]
  ), K = O.find((J) => J.id === D) || null, F = async () => {
    if (!(!D || G)) {
      R(!0), A("");
      try {
        const J = { template: D, locale: s };
        S.trim() && (J.display_name = S.trim()), j.trim() && (J.persona = j.trim());
        const ue = await Ge("/api/admin/quickstart/bots", {
          method: "POST",
          body: J
        });
        c(ue), g(`${h.botCreated} · ${ue.bot?.name || ue.bot?.id || D}`, "ok");
      } catch (J) {
        A(Be(J));
      } finally {
        R(!1);
      }
    }
  };
  if (o)
    return /* @__PURE__ */ d.jsxs("div", { className: "lg-quickstart", children: [
      /* @__PURE__ */ d.jsx(
        lt,
        {
          title: `${h.botCreated} · ${o.bot?.display_name || o.bot?.name || ""}`,
          subtitle: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: o.bot?.id || o.connect.bot_id }),
          actions: /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: u, children: h.done }),
          children: /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
            /* @__PURE__ */ d.jsx(be, { tone: "ok", children: `${h.template} · ${o.template.id}` }),
            /* @__PURE__ */ d.jsx(be, { children: `${h.workflow} · ${o.workflow.workflow_id}` }),
            o.tools.map((J) => /* @__PURE__ */ d.jsx(be, { children: J }, J))
          ] })
        }
      ),
      /* @__PURE__ */ d.jsx(ow, { connect: o.connect, c: h }),
      /* @__PURE__ */ d.jsx(sw, { botId: o.bot?.id || o.connect.bot_id, c: h, t: r.t, notify: g })
    ] });
  if (b)
    return /* @__PURE__ */ d.jsx("div", { className: "lg-quickstart", children: /* @__PURE__ */ d.jsxs(lt, { title: h.title, children: [
      /* @__PURE__ */ d.jsx(Wt, { children: h.loadFailed }),
      /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: b }),
      /* @__PURE__ */ d.jsx("div", { className: "lg-card-foot", children: /* @__PURE__ */ d.jsx(we, { onClick: _, children: h.retry }) })
    ] }) });
  if (!v)
    return /* @__PURE__ */ d.jsx("div", { className: "lg-quickstart", children: /* @__PURE__ */ d.jsx(lt, { title: h.title, children: /* @__PURE__ */ d.jsx(Wt, { children: h.loading }) }) });
  const ie = v.zero_config || {};
  return /* @__PURE__ */ d.jsx("div", { className: "lg-quickstart", children: /* @__PURE__ */ d.jsxs(
    lt,
    {
      title: h.title,
      subtitle: h.tagline,
      actions: /* @__PURE__ */ d.jsx(be, { tone: "ok", children: "zero-config" }),
      children: [
        /* @__PURE__ */ d.jsxs("ol", { className: "lg-steps", "aria-label": h.title, children: [
          /* @__PURE__ */ d.jsx("li", { className: p === 1 ? "active" : p > 1 ? "done" : "", children: h.step1 }),
          /* @__PURE__ */ d.jsx("li", { className: p === 2 ? "active" : p > 2 ? "done" : "", children: h.step2 }),
          /* @__PURE__ */ d.jsx("li", { className: p === 3 ? "active" : "", children: h.step3 })
        ] }),
        p === 1 && /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
          /* @__PURE__ */ d.jsxs("label", { className: "lg-field", children: [
            /* @__PURE__ */ d.jsx("span", { children: h.nameLabel }),
            /* @__PURE__ */ d.jsx(
              Ht,
              {
                "aria-label": h.nameLabel,
                value: S,
                onValueChange: E,
                placeholder: h.namePlaceholder
              }
            )
          ] }),
          /* @__PURE__ */ d.jsxs("label", { className: "lg-field", children: [
            /* @__PURE__ */ d.jsx("span", { children: h.personaLabel }),
            /* @__PURE__ */ d.jsx(
              "textarea",
              {
                className: "lg-textarea",
                "aria-label": h.personaLabel,
                value: j,
                placeholder: h.personaPlaceholder,
                rows: 3,
                maxLength: 600,
                onChange: (J) => N(J.target.value)
              }
            )
          ] }),
          /* @__PURE__ */ d.jsx("div", { className: "lg-card-foot", children: /* @__PURE__ */ d.jsx(we, { variant: "filled", onClick: () => w(2), children: h.next }) })
        ] }),
        p === 2 && /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
          O.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: h.emptyTemplates }),
          /* @__PURE__ */ d.jsx("div", { className: "lg-template-grid", role: "radiogroup", "aria-label": h.step2, children: O.map((J) => /* @__PURE__ */ d.jsxs(
            "button",
            {
              type: "button",
              role: "radio",
              "aria-checked": J.id === D,
              "aria-label": J.name,
              className: "lg-template" + (J.id === D ? " picked" : ""),
              onClick: () => k(J.id),
              children: [
                /* @__PURE__ */ d.jsx("strong", { dir: "auto", children: J.name }),
                /* @__PURE__ */ d.jsx("span", { className: "lg-note", dir: "auto", children: J.summary }),
                /* @__PURE__ */ d.jsxs("span", { className: "lg-chips", children: [
                  /* @__PURE__ */ d.jsx(be, { children: J.id }),
                  /* @__PURE__ */ d.jsx(be, { tone: "info", children: `${J.intents.length} intents` }),
                  /* @__PURE__ */ d.jsx(be, { tone: "info", children: `${J.knowledge_count} sources` })
                ] })
              ]
            },
            J.id
          )) }),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-card-foot", children: [
            /* @__PURE__ */ d.jsx(we, { onClick: () => w(1), children: h.back }),
            /* @__PURE__ */ d.jsx(we, { variant: "filled", disabled: !D, onClick: () => w(3), children: h.next })
          ] })
        ] }),
        p === 3 && /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
          /* @__PURE__ */ d.jsx("p", { className: "lg-view-sub", children: h.summary }),
          /* @__PURE__ */ d.jsx(
            ii,
            {
              items: [
                { label: h.nameLabel, value: S.trim() || K?.name || "—" },
                { label: h.template, value: K ? `${K.name} · ${K.id}` : "—" },
                { label: "persona", value: j.trim() || K?.persona || "—" },
                { label: h.dataDir, value: String(ie.data_dir || "—") },
                { label: h.tokenFile, value: String(ie.admin_token_file || "—") }
              ]
            }
          ),
          H && /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: H }),
          /* @__PURE__ */ d.jsxs("div", { className: "lg-card-foot", children: [
            /* @__PURE__ */ d.jsx(we, { onClick: () => w(2), children: h.back }),
            /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: G, disabled: !D, onClick: F, children: G ? h.creating : h.create })
          ] })
        ] })
      ]
    }
  ) });
}
const uw = {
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
  let s = null;
  try {
    s = r ? JSON.parse(r.textContent || "{}") : null;
  } catch {
    s = null;
  }
  return ps = s && s.admin && s.locales ? s : uw, ps;
}
const Ld = {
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
function Rs(r) {
  const s = Mr(), o = {};
  for (const g of s.locales) o[g.toLowerCase()] = g;
  const c = String(r || "").trim().replace(/_/g, "-").toLowerCase();
  if (!c) return "";
  if (o[c]) return o[c];
  if (Ld[c]) return Ld[c];
  const u = c.split("-")[0];
  return Ld[u] || o[u] || "";
}
function hv() {
  const r = Rs(localStorage.getItem("popopx.locale") || "");
  if (r) return r;
  const s = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"];
  for (const o of s) {
    const c = Rs(o);
    if (c) return c;
  }
  return Mr().fallback || "en";
}
function dw(r) {
  const s = Mr(), o = s.admin[r] || {}, c = s.admin[s.fallback] || {};
  return (u, g) => o[u] || c[u] || g || u;
}
function Hm(r) {
  return Mr().rtl.includes(r);
}
const fw = {
  loopback: { zh: "本地回环", en: "local loopback" },
  tunnel: { zh: "Cloudflare Tunnel", en: "Cloudflare Tunnel" },
  domain: { zh: "自有域名 HTTPS", en: "own domain HTTPS" }
};
function gw(r) {
  const { notify: s } = r, [o, c] = T.useState(null), [u, g] = T.useState(""), [h, v] = T.useState(""), m = T.useCallback(async () => {
    try {
      c(await Ge("/api/setup/status")), g("");
    } catch (E) {
      g(Be(E));
    }
  }, []);
  T.useEffect(() => {
    m().catch(() => {
    });
  }, [m]);
  const b = Rs(hv()).startsWith("zh") ? "zh" : "en", y = o?.guide?.[b] || o?.guide?.en, p = b === "zh" ? "初始化向导与公网接入（Cloudflare Tunnel）" : "Setup wizard & public ingress (Cloudflare Tunnel)", w = async (E, j) => {
    try {
      await navigator.clipboard.writeText(E), v(j), window.setTimeout(() => v(""), 1400);
    } catch {
      s(b === "zh" ? "复制失败" : "Copy failed", "bad");
    }
  }, S = o && o.host && o.port ? `http://${o.host}:${o.port}/setup` : "";
  return /* @__PURE__ */ d.jsxs(
    lt,
    {
      title: p,
      subtitle: b === "zh" ? "向导完成后永久锁定；远程访问（反代/Tunnel）在完成前需要现有管理员令牌。" : "The wizard locks permanently once completed; remote peers need the current admin token before completion.",
      children: [
        u && /* @__PURE__ */ d.jsx(Wt, { children: u }),
        !u && !o && /* @__PURE__ */ d.jsx(Wt, { children: "Loading…" }),
        o && /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
            o.completed ? /* @__PURE__ */ d.jsx(be, { tone: "ok", children: b === "zh" ? "向导已锁定" : "wizard locked" }) : o.locked_reason && o.locked_reason !== "completed" ? /* @__PURE__ */ d.jsx(be, { tone: "warn", children: `${b === "zh" ? "由外部配置管理" : "managed by external config"}: ${o.locked_reason}` }) : /* @__PURE__ */ d.jsx(be, { tone: "info", children: b === "zh" ? "向导可用" : "wizard open" }),
            o.mode && /* @__PURE__ */ d.jsx(be, { children: `${b === "zh" ? "模式" : "mode"}: ${fw[o.mode]?.[b] || o.mode}` }),
            o.domain && /* @__PURE__ */ d.jsx(be, { tone: "info", children: o.domain }),
            o.completed_at && /* @__PURE__ */ d.jsx(be, { children: o.completed_at })
          ] }),
          !o.completed && !o.locked_reason && S && /* @__PURE__ */ d.jsxs("p", { className: "lg-note", children: [
            b === "zh" ? "未完成初始化：打开 " : "Setup is open: visit ",
            /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: S }),
            b === "zh" ? " 在浏览器里完成三步初始化。" : " and finish the three-step wizard in a browser."
          ] }),
          y && /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
            /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: /* @__PURE__ */ d.jsx("strong", { children: y.title }) }),
            /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: y.intro }),
            y.steps.map((E, j) => /* @__PURE__ */ d.jsxs("div", { children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: E.title }),
              E.commands.map((N, D) => {
                const k = `${j}:${D}`;
                return /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
                  /* @__PURE__ */ d.jsx("div", { className: "lg-row-main", children: /* @__PURE__ */ d.jsx("pre", { className: "lg-mono lg-pre", dir: "auto", children: N }) }),
                  /* @__PURE__ */ d.jsx("div", { className: "lg-row-controls", children: /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => w(N, k), children: h === k ? b === "zh" ? "已复制" : "Copied" : b === "zh" ? "复制" : "Copy" }) })
                ] }, k);
              })
            ] }, j)),
            /* @__PURE__ */ d.jsx("ul", { className: "lg-note", children: y.notes.map((E, j) => /* @__PURE__ */ d.jsx("li", { children: E }, j)) })
          ] })
        ] })
      ]
    }
  );
}
function hw(r) {
  const { bots: s, status: o, t: c, notify: u } = r, [g, h] = T.useState(null), [v, m] = T.useState([]), [b, y] = T.useState({}), [p, w] = T.useState([]), [S, E] = T.useState([]), [j, N] = T.useState(""), [D, k] = T.useState({}), [G, R] = T.useState({}), [H, A] = T.useState({}), [_, O] = T.useState(!1), [K, F] = T.useState(null), [ie, J] = T.useState(null), [ue, me] = T.useState(null), [le, I] = T.useState(null), [Y, re] = T.useState(""), V = T.useCallback(async () => {
    const [Z, se] = await Promise.all([
      Ge("/api/admin/config"),
      Ge("/api/admin/plugins")
    ]);
    h(Z), m(Array.isArray(se.plugins) ? se.plugins : []), y(se.failures || {});
    try {
      const Se = await Ge("/api/admin/providers");
      w(Array.isArray(Se.providers) ? Se.providers : []), E(Array.isArray(Se.kinds) ? Se.kinds : []), N("");
    } catch (Se) {
      w([]), N(Be(Se));
    }
    const P = {}, ce = {};
    await Promise.all(
      s.map(async (Se) => {
        const C = String(Se.id);
        try {
          P[C] = await Ge(`/api/admin/bots/${encodeURIComponent(C)}/scope`);
        } catch {
        }
        try {
          ce[C] = await Ge(`/api/admin/tokens/${encodeURIComponent(C)}`);
        } catch {
        }
      })
    ), k(P), R((Se) => {
      const C = {};
      for (const ee of s) {
        const de = String(ee.id);
        C[de] = Se[de] !== void 0 ? Se[de] : String(P[de]?.capp_t || "");
      }
      return C;
    }), A(ce);
  }, [s]);
  T.useEffect(() => {
    V().catch((Z) => u(Be(Z), "bad"));
  }, [V, u]);
  const ge = async (Z) => {
    re("scope:" + Z);
    try {
      await Ge(`/api/admin/bots/${encodeURIComponent(Z)}/scope`, {
        method: "PUT",
        body: { capp_t: G[Z] ?? "" }
      }), u(c("msg_saved"), "ok"), V().catch(() => {
      });
    } catch (se) {
      u(Be(se), "bad");
    } finally {
      re("");
    }
  }, Te = async (Z, se) => {
    re("plugin:" + Z.plugin_id);
    try {
      await Ge(`/api/admin/plugins/${encodeURIComponent(Z.plugin_id)}`, {
        method: "PATCH",
        body: { enabled: se }
      }), V().catch(() => {
      });
    } catch (P) {
      u(Be(P), "bad");
    } finally {
      re("");
    }
  }, xe = async () => {
    if (K) {
      re("rotate:" + K.id);
      try {
        const Z = await Ge(`/api/admin/tokens/${encodeURIComponent(K.id)}/rotate`, {
          method: "POST",
          body: {}
        });
        F(null), I({ bot: String(K.id), token: String(Z.bot_token || "") }), V().catch(() => {
        });
      } catch (Z) {
        u(Be(Z), "bad");
      } finally {
        re("");
      }
    }
  }, He = async () => {
    if (ie) {
      re("revoke:" + ie.id);
      try {
        await Ge(`/api/admin/tokens/${encodeURIComponent(ie.id)}/revoke`, {
          method: "POST",
          body: {}
        }), J(null), u(c("msg_saved"), "ok"), V().catch(() => {
        });
      } catch (Z) {
        u(Be(Z), "bad");
      } finally {
        re("");
      }
    }
  }, M = async (Z, se) => {
    re("provider:" + Z.id);
    try {
      await Ge(`/api/admin/providers/${encodeURIComponent(Z.id)}`, {
        method: "POST",
        body: { enabled: se }
      }), V().catch(() => {
      });
    } catch (P) {
      u(Be(P), "bad");
    } finally {
      re("");
    }
  }, W = async (Z) => {
    re("probe:" + Z.id);
    try {
      const se = await Ge(`/api/admin/providers/${encodeURIComponent(Z.id)}/probe`, {
        method: "POST",
        body: {}
      });
      u(`${Z.name}: ${JSON.stringify(se).slice(0, 180)}`, "ok"), V().catch(() => {
      });
    } catch (se) {
      u(Be(se), "bad");
    } finally {
      re("");
    }
  }, ne = async () => {
    if (ue) {
      re("delete-provider:" + ue.id);
      try {
        await Ge(`/api/admin/providers/${encodeURIComponent(ue.id)}`, { method: "DELETE" }), me(null), u(c("msg_saved"), "ok"), V().catch(() => {
        });
      } catch (Z) {
        u(Be(Z), "bad");
      } finally {
        re("");
      }
    }
  }, oe = async () => {
    if (le)
      try {
        await navigator.clipboard.writeText(le.token), u(c("action_copy"), "ok");
      } catch (Z) {
        u(Be(Z), "bad");
      }
  }, he = [
    ...Array.isArray(g?.warnings) ? g.warnings : [],
    ...Array.isArray(g?.permission_warnings) ? g.permission_warnings : []
  ];
  return /* @__PURE__ */ d.jsxs("div", { className: "lg-view", children: [
    /* @__PURE__ */ d.jsxs("div", { className: "lg-view-head", children: [
      /* @__PURE__ */ d.jsxs("div", { children: [
        /* @__PURE__ */ d.jsx("h1", { children: "Instance & security" }),
        /* @__PURE__ */ d.jsx("p", { className: "lg-view-sub", children: "Loopback control ports (5230–5299), default-deny capability scopes, plugin switches, provider keys and Bot token rotation — everything here stays on this machine." })
      ] }),
      /* @__PURE__ */ d.jsx(we, { onClick: () => V().catch((Z) => u(Be(Z), "bad")), children: c("action_refresh") })
    ] }),
    g && /* @__PURE__ */ d.jsxs(lt, { title: "Studio configuration", subtitle: "GET /api/admin/config", children: [
      /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
        /* @__PURE__ */ d.jsx(be, { tone: g.loopback_only ? "ok" : "bad", children: `${g.host}:${g.port}` }),
        /* @__PURE__ */ d.jsx(be, { tone: g.loopback_only ? "ok" : "bad", children: g.loopback_only ? "loopback only" : "LAN exposed" }),
        /* @__PURE__ */ d.jsx(be, { tone: g.allow_lan ? "warn" : "ok", children: g.allow_lan ? "allow_lan on" : "allow_lan off" }),
        /* @__PURE__ */ d.jsx(be, { children: `ws ${g.ws_port_base}–${g.ws_port_max} · 127.0.0.1` }),
        /* @__PURE__ */ d.jsx(be, { tone: g.token_configured ? "ok" : "bad", children: g.token_configured ? `admin token ${g.token_masked}` : "admin token missing" }),
        /* @__PURE__ */ d.jsx(be, { tone: g.cli_present ? "ok" : "warn", children: g.cli_present ? "popopx-cli present" : "popopx-cli missing" }),
        o?.schema_version !== void 0 && /* @__PURE__ */ d.jsx(be, { children: `schema v${o.schema_version}` })
      ] }),
      /* @__PURE__ */ d.jsx(
        ii,
        {
          items: [
            { label: "Data dir", value: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: g.data_dir }) },
            { label: "CLI binary", value: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: g.cli_bin_path }) },
            { label: "Default locale", value: g.default_locale || "en" }
          ]
        }
      ),
      he.length > 0 && /* @__PURE__ */ d.jsx("div", { className: "lg-stack", children: he.map((Z, se) => /* @__PURE__ */ d.jsx("p", { className: "lg-warn", children: Z }, se)) })
    ] }),
    /* @__PURE__ */ d.jsx(gw, { notify: u }),
    /* @__PURE__ */ d.jsx("div", { className: "lg-grid bots", children: s.map((Z) => {
      const se = String(Z.id), P = D[se], ce = H[se], Se = G[se] ?? "";
      return /* @__PURE__ */ d.jsxs(
        lt,
        {
          title: Z.display_name || Z.name || se,
          subtitle: /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: se }),
          actions: /* @__PURE__ */ d.jsx(be, { tone: Bs(String(Z.status || "draft")), children: String(Z.status || "draft") }),
          children: [
            /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
              /* @__PURE__ */ d.jsxs(be, { title: c("field_port"), children: [
                "port ",
                Z.port
              ] }),
              /* @__PURE__ */ d.jsx(be, { tone: "ok", children: "127.0.0.1 only" }),
              /* @__PURE__ */ d.jsx(be, { tone: P?.scoped ? "ok" : "info", children: P?.scoped ? "capp_t allowlist" : "default-deny" })
            ] }),
            P?.error && /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: `capp_t ${P.error}` }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-chips", children: [
              (P?.grants || []).length === 0 && /* @__PURE__ */ d.jsx(be, { tone: "info", children: "no grants" }),
              (P?.grants || []).map((C, ee) => /* @__PURE__ */ d.jsx(be, { tone: "ok", children: `${C.domain}.${C.action}${C.pattern && C.pattern !== "*" ? " · " + C.pattern : ""}` }, ee))
            ] }),
            /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "capp_t capability scope" }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-form", children: [
              /* @__PURE__ */ d.jsx("div", { className: "lg-grow", children: /* @__PURE__ */ d.jsx(
                Ht,
                {
                  "aria-label": "capp_t",
                  value: Se,
                  onValueChange: (C) => R((ee) => ({ ...ee, [se]: C })),
                  placeholder: "empty = default-deny"
                }
              ) }),
              /* @__PURE__ */ d.jsx(we, { size: "sm", loading: Y === "scope:" + se, onClick: () => ge(se), children: c("action_save") })
            ] }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
              /* @__PURE__ */ d.jsxs("div", { className: "lg-row-main", children: [
                /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: c("field_token") }),
                /* @__PURE__ */ d.jsxs("div", { className: "lg-mono", dir: "auto", children: [
                  ce ? ce.token_masked : "…",
                  ce?.revoked && /* @__PURE__ */ d.jsx(be, { tone: "bad", children: "revoked" })
                ] }),
                ce?.updated_at ? /* @__PURE__ */ d.jsx("div", { className: "lg-note", children: As(ce.updated_at) }) : null
              ] }),
              /* @__PURE__ */ d.jsxs("div", { className: "lg-row-controls", children: [
                /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => F(Z), children: "Rotate" }),
                /* @__PURE__ */ d.jsx(we, { size: "sm", destructive: !0, onClick: () => J(Z), children: "Revoke" })
              ] })
            ] })
          ]
        },
        se
      );
    }) }),
    s.length === 0 && /* @__PURE__ */ d.jsx(lt, { title: c("nav_bots"), children: /* @__PURE__ */ d.jsx(Wt, { children: c("bots_empty") }) }),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-grid two", children: [
      /* @__PURE__ */ d.jsxs(lt, { title: c("nav_plugins"), subtitle: "PATCH /api/admin/plugins/{id}", children: [
        v.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: "No plugins loaded." }),
        v.map((Z) => /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
          /* @__PURE__ */ d.jsxs("div", { className: "lg-row-main", children: [
            /* @__PURE__ */ d.jsxs("div", { className: "lg-row-title", children: [
              /* @__PURE__ */ d.jsx("strong", { children: Z.name || Z.plugin_id }),
              /* @__PURE__ */ d.jsx(be, { children: Z.scope || "shared" }),
              /* @__PURE__ */ d.jsx(be, { tone: "info", children: Z.plugin_id })
            ] }),
            /* @__PURE__ */ d.jsxs("div", { className: "lg-note", children: [
              "processed ",
              Z.processed ?? 0,
              " · replied ",
              Z.replied ?? 0,
              " · denied ",
              Z.denied ?? 0,
              " · errors ",
              Z.errors ?? 0
            ] }),
            (Z.last_error || b[Z.plugin_id]) && /* @__PURE__ */ d.jsx("div", { className: "lg-error", children: Z.last_error || b[Z.plugin_id] })
          ] }),
          /* @__PURE__ */ d.jsx("div", { className: "lg-row-controls", children: /* @__PURE__ */ d.jsxs("label", { className: "lg-toggle", children: [
            /* @__PURE__ */ d.jsx(
              ni,
              {
                "aria-label": `${Z.plugin_id} enabled`,
                checked: !!Z.enabled,
                onCheckedChange: (se) => Te(Z, se)
              }
            ),
            /* @__PURE__ */ d.jsx("span", { children: Z.enabled ? c("action_enable") : c("action_disable") })
          ] }) })
        ] }, Z.plugin_id))
      ] }),
      /* @__PURE__ */ d.jsxs(
        lt,
        {
          title: "Model providers",
          subtitle: "Keys are masked at rest and only the last 4 characters are returned.",
          actions: /* @__PURE__ */ d.jsx(we, { size: "sm", variant: "filled", onClick: () => O(!0), children: "Add provider" }),
          children: [
            j && /* @__PURE__ */ d.jsx(Wt, { children: j }),
            !j && p.length === 0 && /* @__PURE__ */ d.jsx(Wt, { children: "No provider configured yet." }),
            p.map((Z) => /* @__PURE__ */ d.jsxs("div", { className: "lg-row", children: [
              /* @__PURE__ */ d.jsxs("div", { className: "lg-row-main", children: [
                /* @__PURE__ */ d.jsxs("div", { className: "lg-row-title", children: [
                  /* @__PURE__ */ d.jsx("strong", { children: Z.name }),
                  /* @__PURE__ */ d.jsx(be, { tone: "info", children: Z.kind }),
                  Z.model && /* @__PURE__ */ d.jsx(be, { children: Z.model }),
                  /* @__PURE__ */ d.jsx(be, { tone: Z.enabled ? "ok" : void 0, children: Z.enabled ? "enabled" : "disabled" })
                ] }),
                /* @__PURE__ */ d.jsxs("div", { className: "lg-note lg-mono", dir: "auto", children: [
                  Z.base_url || "default endpoint",
                  " · ",
                  Z.api_key || "no key",
                  Z.last_probe_status ? ` · probe ${Z.last_probe_status}` : ""
                ] })
              ] }),
              /* @__PURE__ */ d.jsxs("div", { className: "lg-row-controls", children: [
                /* @__PURE__ */ d.jsx(
                  ni,
                  {
                    "aria-label": `${Z.name} enabled`,
                    checked: !!Z.enabled,
                    onCheckedChange: (se) => M(Z, se)
                  }
                ),
                /* @__PURE__ */ d.jsx(we, { size: "sm", loading: Y === "probe:" + Z.id, onClick: () => W(Z), children: c("action_test") }),
                /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: () => me(Z), children: c("action_delete") })
              ] })
            ] }, Z.id))
          ]
        }
      )
    ] }),
    /* @__PURE__ */ d.jsx(
      lt,
      {
        title: c("a2a_audit"),
        subtitle: "admin_audit_logs · zero plaintext secrets; CSV and JSON are generated on the server.",
        children: /* @__PURE__ */ d.jsxs("div", { className: "lg-card-foot", children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => Um("csv").catch((Z) => u(Be(Z), "bad")), children: "Export CSV" }),
          /* @__PURE__ */ d.jsx(we, { onClick: () => Um("json").catch((Z) => u(Be(Z), "bad")), children: "Export JSON" })
        ] })
      }
    ),
    /* @__PURE__ */ d.jsx(
      pw,
      {
        open: _,
        kinds: S.length ? S : ["openai"],
        t: c,
        notify: u,
        onClose: () => O(!1),
        onSaved: () => {
          O(!1), u(c("msg_saved"), "ok"), V().catch(() => {
          });
        }
      }
    ),
    /* @__PURE__ */ d.jsx(
      Ss,
      {
        open: K !== null,
        onOpenChange: (Z) => {
          Z || F(null);
        },
        title: "Rotate bot token?",
        description: K ? `${K.id} — the old token stops working on the next request. The new plaintext is shown exactly once.` : "",
        actions: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => F(null), children: c("action_cancel") }),
          /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: Y === "rotate:" + K?.id, onClick: xe, children: "Rotate" })
        ] })
      }
    ),
    /* @__PURE__ */ d.jsx(
      Ss,
      {
        open: ie !== null,
        onOpenChange: (Z) => {
          Z || J(null);
        },
        title: "Revoke bot token?",
        description: ie ? `${ie.id} — the token becomes unusable immediately and cannot be restored; rotate afterwards to issue a new one.` : "",
        actions: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => J(null), children: c("action_cancel") }),
          /* @__PURE__ */ d.jsx(we, { destructive: !0, loading: Y === "revoke:" + ie?.id, onClick: He, children: "Revoke" })
        ] })
      }
    ),
    /* @__PURE__ */ d.jsx(
      Ss,
      {
        open: ue !== null,
        onOpenChange: (Z) => {
          Z || me(null);
        },
        title: "Delete provider?",
        description: ue ? `${ue.name} · ${ue.kind}` : "",
        actions: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => me(null), children: c("action_cancel") }),
          /* @__PURE__ */ d.jsx(we, { destructive: !0, loading: Y === "delete-provider:" + ue?.id, onClick: ne, children: c("action_delete") })
        ] })
      }
    ),
    /* @__PURE__ */ d.jsx(
      oi,
      {
        open: le !== null,
        onOpenChange: (Z) => {
          Z || I(null);
        },
        title: "New Bot token",
        footer: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
          /* @__PURE__ */ d.jsx(we, { onClick: () => I(null), children: "Done" }),
          /* @__PURE__ */ d.jsx(we, { variant: "filled", onClick: oe, children: c("action_copy") })
        ] }),
        children: /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
          /* @__PURE__ */ d.jsx("p", { className: "lg-warn", children: "Shown once — store it now. The ledger and audit log only keep the mask." }),
          /* @__PURE__ */ d.jsx(Ht, { "aria-label": "New bot token", value: le?.token || "", readOnly: !0, onValueChange: () => {
          } }),
          /* @__PURE__ */ d.jsx("p", { className: "lg-note lg-mono", dir: "auto", children: le?.bot })
        ] })
      }
    )
  ] });
}
function pw(r) {
  const { open: s, kinds: o, t: c, notify: u, onClose: g, onSaved: h } = r, [v, m] = T.useState(""), [b, y] = T.useState("openai"), [p, w] = T.useState(""), [S, E] = T.useState(""), [j, N] = T.useState(""), [D, k] = T.useState(""), [G, R] = T.useState(!1);
  T.useEffect(() => {
    o.length && !o.includes(b) && y(o[0]);
  }, [o, b]);
  const H = async () => {
    R(!0);
    try {
      await Ge("/api/admin/providers", {
        method: "POST",
        body: {
          name: v,
          kind: b,
          base_url: p,
          model: S,
          api_key: j,
          note: D,
          enabled: !0
        }
      }), m(""), w(""), E(""), N(""), k(""), h();
    } catch (A) {
      u(Be(A), "bad");
    } finally {
      R(!1);
    }
  };
  return /* @__PURE__ */ d.jsx(
    oi,
    {
      open: s,
      onOpenChange: (A) => {
        A || g();
      },
      title: "Add model provider",
      footer: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
        /* @__PURE__ */ d.jsx(we, { onClick: g, children: c("action_cancel") }),
        /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: G, disabled: !v.trim(), onClick: H, children: c("action_save") })
      ] }),
      children: /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: c("field_name") }),
        /* @__PURE__ */ d.jsx(Ht, { "aria-label": c("field_name"), value: v, onValueChange: m }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "Kind" }),
        /* @__PURE__ */ d.jsx(
          Na,
          {
            "aria-label": "Kind",
            items: o.map((A) => ({ value: A, label: A })),
            value: b,
            onValueChange: y
          }
        ),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "Base URL" }),
        /* @__PURE__ */ d.jsx(Ht, { "aria-label": "Base URL", value: p, onValueChange: w, placeholder: "https://…" }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "Model" }),
        /* @__PURE__ */ d.jsx(Ht, { "aria-label": "Model", value: S, onValueChange: E }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "API key" }),
        /* @__PURE__ */ d.jsx(Ht, { "aria-label": "API key", type: "password", value: j, onValueChange: N }),
        /* @__PURE__ */ d.jsx("div", { className: "lg-field-label", children: "Note" }),
        /* @__PURE__ */ d.jsx(Ht, { "aria-label": "Note", value: D, onValueChange: k })
      ] })
    }
  );
}
function mw(r) {
  const { overview: s, status: o, t: c } = r, u = s ? !!s.loopback_only : !0, g = Number(s?.bots?.total ?? 0), h = Number(s?.running ?? 0), v = Number(s?.messages?.incoming ?? 0) + Number(s?.messages?.outgoing ?? 0), m = !!s?.cli_present, b = s && o ? [
    { label: "API", tone: "ok" },
    { label: `${s.host}:${s.port}`, tone: u ? "ok" : "bad", mono: !0 },
    { label: u ? "Loopback only" : "LAN exposed", tone: u ? "ok" : "bad" },
    { label: `v${s.version || "?"}`, mono: !0 },
    { label: `schema v${o?.schema_version ?? "?"}`, mono: !0 },
    { label: `${h}/${g} ${c("dash_running")}`, tone: h > 0 ? "ok" : void 0 },
    { label: `${Nl(v)} messages` },
    { label: m ? "popopx-cli ready" : "popopx-cli missing", tone: m ? "ok" : "warn" }
  ] : [{ label: "Connecting…", tone: "warn" }];
  return /* @__PURE__ */ d.jsx(hf, { className: "lg-capsule", style: { borderRadius: 999 }, children: b.map((y, p) => /* @__PURE__ */ d.jsxs("span", { className: "lg-cap-item", children: [
    p > 0 && /* @__PURE__ */ d.jsx("span", { className: "lg-cap-divider", "aria-hidden": "true" }),
    /* @__PURE__ */ d.jsx(W2, { tone: y.tone }),
    y.mono ? /* @__PURE__ */ d.jsx("span", { className: "lg-mono", dir: "auto", children: y.label }) : /* @__PURE__ */ d.jsx("span", { children: y.label })
  ] }, p)) });
}
function vw(r) {
  const { open: s, canClose: o = !1, onClose: c, onDone: u, t: g } = r, [h, v] = T.useState(""), [m, b] = T.useState(""), [y, p] = T.useState(!1), w = async () => {
    const S = h.trim();
    if (!S) {
      b(g("msg_unauthorized"));
      return;
    }
    p(!0), b("");
    try {
      await K2(S), v(""), u();
    } catch (E) {
      b(Be(E));
    } finally {
      p(!1);
    }
  };
  return /* @__PURE__ */ d.jsx(
    oi,
    {
      open: s,
      dismissible: o,
      closeButton: o,
      onOpenChange: (S) => {
        !S && o && c?.();
      },
      size: "sm",
      title: g("field_token"),
      footer: /* @__PURE__ */ d.jsxs(d.Fragment, { children: [
        o && /* @__PURE__ */ d.jsx(we, { onClick: c, children: g("action_cancel") }),
        /* @__PURE__ */ d.jsx(we, { variant: "filled", loading: y, onClick: w, children: g("action_save") })
      ] }),
      children: /* @__PURE__ */ d.jsxs("div", { className: "lg-stack", children: [
        /* @__PURE__ */ d.jsx("p", { className: "lg-note", children: g("msg_unauthorized") }),
        /* @__PURE__ */ d.jsx(
          Ht,
          {
            "aria-label": g("field_token"),
            type: "password",
            value: h,
            onValueChange: v,
            placeholder: "X-Studio-Token"
          }
        ),
        m && /* @__PURE__ */ d.jsx("p", { className: "lg-error", children: m })
      ] })
    }
  );
}
function bw() {
  const [r, s] = T.useState(hv), o = T.useMemo(() => dw(r), [r]), [c, u] = T.useState("overview"), [g, h] = T.useState("checking"), [v, m] = T.useState(null), [b, y] = T.useState(null), [p, w] = T.useState(null), [S, E] = T.useState({}), [j, N] = T.useState(null), [D, k] = T.useState(!1), [G, R] = T.useState(null), H = T.useRef(void 0), A = T.useCallback((le, I = "ok") => {
    R({ text: le, tone: I }), H.current && window.clearTimeout(H.current), H.current = window.setTimeout(() => R(null), 4200);
  }, []);
  T.useEffect(() => {
    document.documentElement.lang = r, document.documentElement.dir = Hm(r) ? "rtl" : "ltr";
  }, [r]), T.useEffect(() => {
    let le = !1;
    return F2().then((I) => {
      le || h(I ? "yes" : "no");
    }), () => {
      le = !0;
    };
  }, []), T.useEffect(() => {
    const le = () => h("no");
    return window.addEventListener("lg-console-unauthorized", le), () => window.removeEventListener("lg-console-unauthorized", le);
  }, []), T.useEffect(() => {
    const le = (I) => {
      if (I.key !== "popopx.locale") return;
      const Y = Rs(I.newValue || "");
      Y && s(Y);
    };
    return window.addEventListener("storage", le), () => window.removeEventListener("storage", le);
  }, []), T.useEffect(() => () => {
    H.current && window.clearTimeout(H.current);
  }, []);
  const _ = T.useCallback(async () => {
    if (g === "yes")
      try {
        const [le, I, Y] = await Promise.all([
          Ge("/api/admin/overview"),
          Ge("/api/admin/status"),
          Ge("/api/admin/bots")
        ]);
        m(le), y(I), w(Y);
      } catch (le) {
        if (le instanceof Tr && le.status === 401) return;
        A(Be(le), "bad");
      }
  }, [g, A]);
  T.useEffect(() => {
    if (g !== "yes") return;
    _();
    const le = window.setInterval(_, 8e3);
    return () => window.clearInterval(le);
  }, [g, _]);
  const O = T.useMemo(
    () => Array.isArray(p?.bots) ? p.bots : [],
    [p]
  ), K = O.map((le) => String(le.id)).join(",");
  T.useEffect(() => {
    if (g !== "yes" || !K) return;
    let le = !1;
    const I = K.split(",");
    return Promise.all(
      I.map(async (Y) => {
        try {
          const re = await Ge(`/api/admin/bots/${encodeURIComponent(Y)}/scope`);
          return [Y, re];
        } catch {
          return [Y, null];
        }
      })
    ).then((Y) => {
      if (le) return;
      const re = {};
      for (const [V, ge] of Y) ge && (re[V] = ge);
      E(re);
    }).catch(() => {
    }), () => {
      le = !0;
    };
  }, [g, K]);
  const F = (le) => {
    s(le), localStorage.setItem("popopx.locale", le);
  }, ie = T.useCallback(async () => {
    await J2(), m(null), y(null), w(null), E({}), h("no");
  }, []), J = T.useMemo(() => {
    const le = Mr();
    return le.locales.map((I) => ({
      value: I,
      label: le.labels[I] || I
    }));
  }, []), ue = () => {
    _();
  }, me = c === "overview" && (j !== null || O.length === 0 && !D);
  return /* @__PURE__ */ d.jsxs("div", { className: "lg-app", "data-theme": "dark", dir: Hm(r) ? "rtl" : "ltr", children: [
    /* @__PURE__ */ d.jsx(G2, {}),
    /* @__PURE__ */ d.jsxs("div", { className: "lg-stage", children: [
      /* @__PURE__ */ d.jsx("div", { className: "lg-toolbar-wrap", children: /* @__PURE__ */ d.jsx(
        q2,
        {
          "aria-label": o("app_title"),
          items: [
            [{ label: o("action_refresh"), onSelect: ue }],
            /* @__PURE__ */ d.jsx(L2, { title: o("app_title"), subtitle: o("app_tagline") }, "title"),
            "spacer",
            /* @__PURE__ */ d.jsx(
              O2,
              {
                "aria-label": "Console view",
                items: [
                  { value: "overview", label: o("nav_dashboard") },
                  { value: "orchestration", label: o("nav_orch") },
                  { value: "security", label: o("nav_security", "Security") }
                ],
                value: c,
                onValueChange: (le) => u(le)
              },
              "nav"
            ),
            [{ label: "Classic console", onSelect: () => window.location.assign("?classic=1") }]
          ]
        }
      ) }),
      /* @__PURE__ */ d.jsxs("div", { className: "lg-capsulebar", children: [
        /* @__PURE__ */ d.jsx(mw, { overview: v, status: b, t: o }),
        /* @__PURE__ */ d.jsx("span", { className: "lg-spacer" }),
        /* @__PURE__ */ d.jsx(
          Na,
          {
            "aria-label": o("language"),
            items: J,
            value: r,
            onValueChange: F
          }
        ),
        g === "yes" && /* @__PURE__ */ d.jsx(we, { size: "sm", onClick: ie, children: o("action_logout", "Sign out") })
      ] }),
      /* @__PURE__ */ d.jsxs("div", { className: "lg-body", children: [
        me && /* @__PURE__ */ d.jsx(
          cw,
          {
            locale: r,
            t: o,
            created: j,
            notify: A,
            onCreated: (le) => {
              N(le), _();
            },
            onDismiss: () => {
              N(null), k(!0);
            }
          }
        ),
        c === "overview" && /* @__PURE__ */ d.jsx(
          lw,
          {
            overview: v,
            botsData: p,
            scopes: S,
            t: o,
            reload: _,
            notify: A,
            suppressEmpty: me
          }
        ),
        c === "orchestration" && /* @__PURE__ */ d.jsx(P2, { bots: O, t: o, notify: A }),
        c === "security" && /* @__PURE__ */ d.jsx(hw, { bots: O, status: b, t: o, notify: A })
      ] })
    ] }),
    /* @__PURE__ */ d.jsx(
      vw,
      {
        open: g === "no",
        canClose: !1,
        onDone: () => h("yes"),
        t: o
      }
    ),
    G && /* @__PURE__ */ d.jsx(hf, { className: "lg-toast" + (G.tone === "bad" ? " bad" : ""), style: { borderRadius: 999 }, children: /* @__PURE__ */ d.jsx("span", { children: G.text }) })
  ] });
}
Q2();
if (window.__LG_CONSOLE__) {
  const r = document.createElement("style");
  r.id = "lg-console-style", r.textContent = wy, document.head.appendChild(r);
  const s = document.createElement("div");
  s.id = "lg-console-root", document.body.appendChild(s), yy.createRoot(s).render(
    /* @__PURE__ */ d.jsx(T.StrictMode, { children: /* @__PURE__ */ d.jsx(bw, {}) })
  ), window.__LG_MOUNTED__ = !0;
}
