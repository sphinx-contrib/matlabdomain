classdef Temp
    % TEMP Property methods and a converter.
    properties
        Value % VALUE A property with get and set methods.
    end
    methods
        function obj = Temp(v)
            % TEMP Make one.
            obj.Value = v;
        end
        function v = get.Value(obj)
            % GET.VALUE The getter.
            v = obj.Value;
        end
        function obj = set.Value(obj, v)
            % SET.VALUE The setter.
            obj.Value = v;
        end
        function k = zoo.Kelvin(obj)
            % ZOO.KELVIN A converter to another class.
            k = obj.Value + 273.15;
        end
        function d = double(obj)
            % DOUBLE A converter to a built-in.
            d = obj.Value;
        end
        function warm(obj)
        end
    end
end
