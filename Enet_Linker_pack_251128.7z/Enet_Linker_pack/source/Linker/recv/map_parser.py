import os


class Map_parser:
    def __init__(self):
        self.map_path: str|None = None
        self.dict_map: dict[str, int] = dict()

    def set_map_path(self, path: str) -> bool:
        self.map_path = path
        if os.path.exists(path):
            return True
        return False
            

    def parse_map(self):
        if self.map_path == None:
            return
        if not os.path.exists(self.map_path):
            return
        
        self.dict_map.clear()
        with open(self.map_path, 'r', encoding = 'utf-8') as f:
            contents = f.readlines()

        is_symbol_map_area = False
        is_start_symbol_map = False
        for l in contents:
            l = l.strip(' \n')
            if l == '':
                continue

            if (not is_symbol_map_area) and 'global symbols: sorted by symbol address' in l.lower():
                is_symbol_map_area = True
                continue

            if (not is_start_symbol_map) and is_symbol_map_area:
                tmp_lower_str = l.lower()
                if 'page' in tmp_lower_str and 'address' in tmp_lower_str and 'name' in tmp_lower_str:
                    is_start_symbol_map = True
                    continue
            
            if is_start_symbol_map:
                tmp_name_address = [x for x in l.split(' ') if x]
                if len(tmp_name_address) == 3:
                    try:
                        tmp_address = int(tmp_name_address[1], base = 16)
                    except BaseException:
                        continue
                    else:
                        if tmp_name_address[1].lower() == 'ffffffff':
                            break
                        self.dict_map[tmp_name_address[2]] = tmp_address

    def get_adress(self, name: str) -> int:
        self.parse_map()
        return self.dict_map.get(name, -1)


if __name__ == '__main__':
    map_parser = Map_parser()
    map_parser.set_map_path('./epwm_ex3_synchronization.map')
    print(hex(map_parser.get_adress('pid_kP_x1')))
















