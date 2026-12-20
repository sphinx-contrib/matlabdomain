classdef SubCls
    % SUBCLS A class of the inner namespace nmpkg.sub.
    properties
        Size = 2  % The size.
    end
    methods
        function obj = SubCls()
            % SUBCLS Make one.
        end
        function run(obj, n)
            % RUN Run n times.
        end
    end
    methods (Static)
        function obj = make(n)
            % MAKE A static method.
            obj = nmpkg.sub.SubCls();
        end
    end
end
