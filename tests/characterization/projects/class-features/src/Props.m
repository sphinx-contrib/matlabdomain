classdef Props < handle
    % PROPS Property defaults, specs and attributes.
    properties
        Plain % PLAIN No default, no specs.
        Count (1,1) double {mustBePositive, mustBeInteger} = 3 % COUNT Size, class, validators and a default.
        Label string = "none" % LABEL A class and a default.
        Grid (:,3) = zeros(2, 3) % GRID A size only.
        Table = { ...
            'a', 1; ...
            'b', 2} % TABLE A default over three lines, with continuations.
        Rows = [1 2
            3 4
            5 6] % ROWS A default over three lines, without continuations.
    end
    properties (Constant)
        Max = 10 % MAX A constant.
    end
    properties (Dependent)
        Area % AREA A dependent property.
    end
    properties (SetAccess = private)
        Id = 0 % ID Read-only outside the class.
    end
    properties (SetAccess = immutable, GetAccess = public)
        Born % BORN Set once.
    end
    properties (GetAccess = private)
        Hush % HUSH Not readable outside.
    end
    properties (Access = protected)
        Inner % INNER Protected.
    end
    properties (Access = private)
        Secret % SECRET Private.
    end
    properties (Hidden)
        Shadow % SHADOW Hidden.
    end
    methods
        function a = get.Area(obj)
            a = obj.Count * 2;
        end
    end
end
